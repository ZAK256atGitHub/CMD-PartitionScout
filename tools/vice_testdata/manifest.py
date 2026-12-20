"""Manifest, storage and check of ``test_data/real/`` (Spec 021, research R11).

Runs with Python 3.10 (no ``tomllib``) because the tests use it.
Format: contracts/files.md. Since Spec 024 an entry can list LUN files
(``lun_files``); they are completely zeroed and checked as a stream.
"""

from __future__ import annotations

import hashlib
import json
import lzma
import os
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path
from typing import Any
from collections.abc import Iterator

FORMAT = 1
MANIFEST_NAME = "manifest.json"
MAX_LISTED_RANGES = 20


XZ_CHUNK = 1 << 20


class ManifestError(Exception):
    pass


@dataclass(frozen=True)
class LunFileEntry:
    """One LUN file of the set (Spec 024, data-model.md „Manifest“)."""

    image: str
    size_bytes: int
    sha256_raw: str
    sha256_scrubbed: str

    def to_json(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_json(cls, data: dict[str, Any]) -> LunFileEntry:
        return cls(str(data["image"]), int(data["size_bytes"]), str(data["sha256_raw"]),
                   str(data["sha256_scrubbed"]))


@dataclass(frozen=True)
class ManifestEntry:
    scenario: str
    description: str
    vice_version: str
    created: str
    image: str
    size_bytes: int
    sha256_raw: str
    sha256_scrubbed: str
    zero_ranges: tuple[tuple[int, int], ...]
    deviations: tuple[str, ...] = ()
    rebuild_difference: tuple[tuple[int, int], ...] | None = None
    lun_files: tuple[LunFileEntry, ...] = ()

    def to_json(self) -> dict[str, Any]:
        data = asdict(self)
        data.pop("scenario")
        # Without LUN files no key, so that earlier entries stay byte-identical (Spec 024).
        data.pop("lun_files")
        if self.lun_files:
            data["lun_files"] = [item.to_json() for item in self.lun_files]
        data["zero_ranges"] = [list(item) for item in self.zero_ranges]
        data["deviations"] = list(self.deviations)
        data["rebuild_difference"] = (
            None if self.rebuild_difference is None else [list(item) for item in self.rebuild_difference]
        )
        return data

    @classmethod
    def from_json(cls, scenario: str, data: dict[str, Any]) -> ManifestEntry:
        required = {item.name for item in fields(cls)} - {"scenario", "deviations", "rebuild_difference",
                                                          "lun_files"}
        missing = sorted(required - set(data))
        if missing:
            raise ManifestError(f"Manifesteintrag {scenario!r}: es fehlt {', '.join(missing)}")
        difference = data.get("rebuild_difference")
        return cls(
            scenario=scenario,
            description=str(data["description"]),
            vice_version=str(data["vice_version"]),
            created=str(data["created"]),
            image=str(data["image"]),
            size_bytes=int(data["size_bytes"]),
            sha256_raw=str(data["sha256_raw"]),
            sha256_scrubbed=str(data["sha256_scrubbed"]),
            zero_ranges=tuple((int(a), int(b)) for a, b in data["zero_ranges"]),
            deviations=tuple(data.get("deviations", ())),
            rebuild_difference=None if difference is None else tuple((int(a), int(b)) for a, b in difference),
            lun_files=tuple(LunFileEntry.from_json(item) for item in data.get("lun_files", ())),
        )


@dataclass
class Manifest:
    format: int = FORMAT
    scenarios: dict[str, ManifestEntry] = field(default_factory=dict)

    @classmethod
    def load(cls, path: Path) -> Manifest:
        path = Path(path)
        if not path.exists():
            return cls()
        data = json.loads(path.read_text(encoding="utf-8"))
        if data.get("format") != FORMAT:
            raise ManifestError(f"Unbekanntes Manifestformat: {data.get('format')!r}")
        return cls(FORMAT, {name: ManifestEntry.from_json(name, entry) for name, entry in data.get("scenarios", {}).items()})

    def to_json(self) -> dict[str, Any]:
        return {"format": self.format, "scenarios": {name: self.scenarios[name].to_json() for name in sorted(self.scenarios)}}

    def dump(self, path: Path) -> None:
        write_json_stable(path, self.to_json())


def stable_json_text(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def write_bytes_atomic(path: Path, data: bytes) -> None:
    path = Path(path)
    partial = path.with_name(path.name + ".tmp")
    partial.write_bytes(data)
    os.replace(partial, path)


def write_json_stable(path: Path, data: Any) -> None:
    write_bytes_atomic(path, stable_json_text(data).encode("utf-8"))


def diff_ranges(a: bytes, b: bytes) -> tuple[tuple[int, int], ...]:
    """Contiguous ranges in which ``a`` and ``b`` differ."""
    length = max(len(a), len(b))
    ranges: list[tuple[int, int]] = []
    start = None
    for index in range(length):
        differs = index >= len(a) or index >= len(b) or a[index] != b[index]
        if differs and start is None:
            start = index
        elif not differs and start is not None:
            ranges.append((start, index))
            start = None
    if start is not None:
        ranges.append((start, length))
    return tuple(ranges)


def describe_ranges(ranges: tuple[tuple[int, int], ...]) -> str:
    shown = ", ".join(f"${a:08X}–${b:08X}" for a, b in ranges[:MAX_LISTED_RANGES])
    rest = len(ranges) - MAX_LISTED_RANGES
    return shown + (f" und {rest} weitere" if rest > 0 else "")


def pack_xz(data: bytes) -> bytes:
    return lzma.compress(data, format=lzma.FORMAT_XZ, check=lzma.CHECK_CRC64, preset=9)


def unpack_xz(path: Path) -> bytes:
    return lzma.decompress(Path(path).read_bytes(), format=lzma.FORMAT_XZ)


def iter_xz(path: Path, chunk_size: int = XZ_CHUNK) -> Iterator[bytes]:
    """Unpack an xz file as a stream in pieces of at most ``chunk_size`` bytes."""
    decompressor = lzma.LZMADecompressor(format=lzma.FORMAT_XZ)
    with Path(path).open("rb") as handle:
        while not decompressor.eof:
            if decompressor.needs_input:
                packed = handle.read(chunk_size)
                if not packed:
                    raise ManifestError(f"{Path(path).name}: xz-Datei ist abgeschnitten")
            else:
                packed = b""
            data = decompressor.decompress(packed, max_length=chunk_size)
            if data:
                yield data


def pack_zeros_xz(size: int, target: Path, chunk_size: int = XZ_CHUNK) -> None:
    """Pack ``size`` zero bytes as a stream into ``target`` (zeroed LUN file, Spec 024)."""
    compressor = lzma.LZMACompressor(format=lzma.FORMAT_XZ, check=lzma.CHECK_CRC64, preset=9)
    chunk = bytes(chunk_size)
    partial = Path(target).with_name(Path(target).name + ".tmp")
    with partial.open("wb") as writer:
        for start in range(0, size, chunk_size):
            writer.write(compressor.compress(chunk[:min(chunk_size, size - start)]))
        writer.write(compressor.flush())
    os.replace(partial, target)


def verify_lun_file(directory: Path, item: LunFileEntry) -> None:
    """Check size, checksum and complete zeroing of a LUN file without loading it whole."""
    digest = hashlib.sha256()
    size = 0
    clean = True
    for chunk in iter_xz(Path(directory) / item.image):
        digest.update(chunk)
        size += len(chunk)
        clean = clean and not chunk.strip(b"\0")
    if digest.hexdigest() != item.sha256_scrubbed:
        raise ManifestError(f"{item.image}: SHA-256 {digest.hexdigest()} passt nicht zum Manifest "
                            f"({item.sha256_scrubbed})")
    if size != item.size_bytes:
        raise ManifestError(f"{item.image}: Größe {size} statt {item.size_bytes}")
    if not clean:
        raise ManifestError(f"{item.image}: nicht vollständig genullt")


def verify_entry(real_dir: Path, entry: ManifestEntry, data: bytes | None = None,
                 lun_dir: Path | None = None) -> bytes:
    """Check checksum and zero ranges of a stored image (FR-030).

    Return the unpacked data. ``data`` allows the check before storing,
    ``lun_dir`` is the folder of the packed LUN files (default: ``real_dir``).
    LUN files must be completely zeroed (Spec 024, research R6).
    """
    if data is None:
        data = unpack_xz(Path(real_dir) / entry.image)
    digest = hashlib.sha256(data).hexdigest()
    if digest != entry.sha256_scrubbed:
        raise ManifestError(f"{entry.image}: SHA-256 {digest} passt nicht zum Manifest ({entry.sha256_scrubbed})")
    if len(data) != entry.size_bytes:
        raise ManifestError(f"{entry.image}: Größe {len(data)} statt {entry.size_bytes}")
    for start, end in entry.zero_ranges:
        if data[start:end].strip(b"\0"):
            raise ManifestError(f"{entry.image}: Bereich ${start:08X}–${end:08X} ist nicht genullt")
    for item in entry.lun_files:
        verify_lun_file(lun_dir or real_dir, item)
    return data
