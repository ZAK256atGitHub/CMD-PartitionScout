"""Scrubbing of DHD images with an allow list (Spec 021, research R9).

Only the structures the application reads are kept:

- the configuration block ``$400–$5FF`` relative to the CMD HD start X·512
  (with drive map, location of the partition table and signature at ``$5F0``),
- all sectors of the partition table (256 bytes each).

Generated images: zeroed from the start of the file to the end of the
system partition (HD-DOS, GEOS drivers, boot area); the user partitions
stay; LUN files next to it are zeroed completely (Spec 024, research R7).
Community images: the whole DHD file except the allow list, LUN files
completely. Runs with Python 3.10.

Spec 026 (research D6): with further signatures, their configuration block
and, if readable, their partition table are kept as well; zeroing goes up
to the end of the top system. Without a valid system partition the end is
X + 144 blocks, the size ``create sys`` gives it.
"""

from __future__ import annotations

import hashlib
import lzma
import os
import shutil
import tempfile
from dataclasses import dataclass
from pathlib import Path
from collections.abc import Iterable, Sequence

from cmd_partitionscout.disk_set import find_lun_files
from cmd_partitionscout.partition_table import read_partition_table
from tools.vice_testdata.evaluate import CONFIG_BLOCK_END, CONFIG_BLOCK_START, Evaluation, evaluate

TABLE_SECTOR_SIZE = 256
BLOCK = 512
# create sys always creates the system partition with 144 blocks (line 1660 ``sl=144``, Spec 026 D6).
SYSTEM_PARTITION_BLOCKS = 144


def _further_system(raw_path: Path | None, x_blocks: int) -> tuple[tuple[int, ...], int]:
    """Table sectors (only with a readable table) and end of a further system at X."""
    fallback = (x_blocks + SYSTEM_PARTITION_BLOCKS) * BLOCK
    if raw_path is None:
        return (), fallback
    table = read_partition_table(raw_path, x_blocks * BLOCK)
    if table.status != "success":
        return (), fallback
    end = fallback
    for partition in table.partitions:
        if partition.is_system_partition:
            end = (partition.start_scsi_blocks + partition.size_scsi_blocks) * BLOCK
    return tuple(sector.byte_offset for sector in table.sectors), end


def system_area_end(evaluation: Evaluation, raw_path: Path | None = None) -> int:
    """End of the top system: zeroing goes up to here (Spec 026 D6)."""
    base = (evaluation.x_blocks or 0)
    ends = [evaluation.system_partition_end or (base + SYSTEM_PARTITION_BLOCKS) * BLOCK]
    ends += [_further_system(raw_path, x)[1] for x in evaluation.further_x_blocks]
    return max(ends)


class ScrubError(Exception):
    """Scrubbing not possible or evaluation before ≠ after."""


@dataclass(frozen=True)
class KeptRange:
    file: str
    start: int
    end: int
    what: str


@dataclass(frozen=True)
class ZeroRange:
    file: str
    start: int
    end: int  # exclusive


@dataclass(frozen=True)
class ScrubResult:
    zero_ranges: tuple[ZeroRange, ...]
    kept_ranges: tuple[KeptRange, ...]
    sha256_before: dict[str, str]
    sha256_after: dict[str, str]


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def keep_list(evaluation: Evaluation, file_name: str = "", raw_path: Path | None = None) -> tuple[KeptRange, ...]:
    """Ranges kept by scrubbing (sorted, merged).

    ``raw_path`` is the evaluated file; only with it can the partition
    tables of further systems be read (Spec 026 D6).
    """
    config = evaluation.config_block_range
    if config is None:
        raise ScrubError("Keine CMD-HD-Signatur gefunden; die Strukturen sind nicht sicher erkennbar.")
    base = (evaluation.x_blocks or 0) * 512
    # (start, end, label, first/last table sector or None)
    items: list[list] = [[config[0], config[1], "Konfigurationsblock", None]]
    for offset in evaluation.table_sector_offsets:
        sector = (offset - base) // TABLE_SECTOR_SIZE
        items.append([offset, offset + TABLE_SECTOR_SIZE, "Partitionstabelle", [sector, sector]])
    for x_blocks in evaluation.further_x_blocks:
        other = x_blocks * BLOCK
        label = f"(X = {x_blocks})"
        items.append([other + CONFIG_BLOCK_START, other + CONFIG_BLOCK_END, f"Konfigurationsblock {label}", None])
        for offset in _further_system(raw_path, x_blocks)[0]:
            sector = (offset - other) // TABLE_SECTOR_SIZE
            items.append([offset, offset + TABLE_SECTOR_SIZE, f"Partitionstabelle {label}", [sector, sector]])
    items.sort(key=lambda item: item[0])
    merged: list[list] = []
    for item in items:
        last = merged[-1] if merged else None
        if last is not None and item[0] <= last[1] and item[2] == last[2] and item[2].startswith("Partitionstabelle"):
            last[1] = max(last[1], item[1])
            last[3][1] = item[3][1]
        elif last is not None and item[0] < last[1]:
            last[1] = max(last[1], item[1])
            last[2] = f"{last[2]} + {item[2]}"
        else:
            merged.append(item)
    result = []
    for start, end, what, sectors in merged:
        if sectors is not None:
            first, last_sector = sectors
            what = f"{what} Sektor {first}" if first == last_sector else f"{what} Sektoren {first}–{last_sector}"
        result.append(KeptRange(file_name, start, end, what))
    return tuple(result)


def zero_except(data: bytearray, start: int, end: int, keep: Iterable[KeptRange], file_name: str = "") -> tuple[ZeroRange, ...]:
    """Zero ``data[start:end]`` except the ranges from ``keep``."""
    end = min(end, len(data))
    zeros: list[ZeroRange] = []
    position = start
    for item in sorted(keep, key=lambda k: k.start):
        if item.end <= position or item.start >= end:
            continue
        if item.start > position:
            zeros.append(ZeroRange(file_name, position, item.start))
        position = max(position, item.end)
    if position < end:
        zeros.append(ZeroRange(file_name, position, end))
    for zero in zeros:
        data[zero.start:zero.end] = bytes(zero.end - zero.start)
    return tuple(zeros)


def _compare(before: Evaluation, after: Evaluation) -> None:
    if before != after:
        raise ScrubError("Die Auswertung der Anwendung weicht nach dem Scrubben ab.")


def zeros_sha256(size: int) -> str:
    """SHA-256 of ``size`` zero bytes without creating them all at once."""
    digest = hashlib.sha256()
    chunk = bytes(1 << 20)
    for start in range(0, size, len(chunk)):
        digest.update(chunk[:min(len(chunk), size - start)])
    return digest.hexdigest()


def _sparse_zeros(path: Path, size: int) -> None:
    with Path(path).open("wb") as handle:
        handle.truncate(size)


def scrub_generated(raw_path: Path, dest_path: Path, keep: Sequence[KeptRange] | None = None) -> ScrubResult:
    """Scrub an image generated by VICE (FR-022, FR-023).

    LUN files next to ``raw_path`` count as completely zeroed: the evaluation
    is compared over the whole set with zeroed LUN files of the same size
    (Spec 024, research R7). Only the DHD file is stored at ``dest_path``;
    the caller packs the LUN files as zeros.
    ``keep`` is only for tests: a different allow list.
    """
    raw_path, dest_path = Path(raw_path), Path(dest_path)
    before = evaluate(raw_path)
    if before.x_blocks is None:
        raise ScrubError("Keine CMD-HD-Signatur gefunden.")
    keep = tuple(keep) if keep is not None else keep_list(before, dest_path.name, raw_path)
    data = bytearray(raw_path.read_bytes())
    zeros = zero_except(data, 0, system_area_end(before, raw_path), keep, dest_path.name)
    luns = find_lun_files(raw_path)[1:]

    with tempfile.TemporaryDirectory() as tmp:
        candidate = Path(tmp) / raw_path.name
        candidate.write_bytes(data)
        for lun in luns:
            _sparse_zeros(Path(tmp) / lun.path.name, lun.size_bytes)
        _compare(before, evaluate(candidate))
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        partial = dest_path.with_name(dest_path.name + ".tmp")
        shutil.copyfile(candidate, partial)
        os.replace(partial, dest_path)
    sha_before = {dest_path.name: hashlib.sha256(raw_path.read_bytes()).hexdigest()}
    sha_after = {dest_path.name: hashlib.sha256(bytes(data)).hexdigest()}
    for lun in luns:
        sha_before[lun.path.name] = sha256_of(lun.path)
        sha_after[lun.path.name] = zeros_sha256(lun.size_bytes)
        zeros += (ZeroRange(lun.path.name, 0, lun.size_bytes),)
    return ScrubResult(
        zero_ranges=zeros,
        kept_ranges=tuple(keep),
        sha256_before=sha_before,
        sha256_after=sha_after,
    )


def scrub_community(source_dhd: Path, dest_dir: Path, force: bool = False, xz: bool = False) -> ScrubResult:
    """Scrub a community image with its LUN files into ``dest_dir`` (FR-026, FR-027)."""
    source_dhd = Path(source_dhd).resolve()
    dest_dir = Path(dest_dir).resolve()
    if not source_dhd.is_file():
        raise ScrubError(f"Quelle nicht gefunden: {source_dhd}")
    if dest_dir == source_dhd.parent:
        raise ScrubError("Der Zielordner ist der Ordner der Quelle; die Quelle würde überschrieben.")
    before = evaluate(source_dhd)
    keep = keep_list(before, source_dhd.name, source_dhd)
    files = [lun.path for lun in find_lun_files(source_dhd)]
    targets = [dest_dir / path.name for path in files]
    if not force:
        existing = [str(target) for target in targets if target.exists()]
        if existing:
            raise ScrubError("Im Zielordner gibt es schon: " + ", ".join(existing) + " (mit --force überschreiben)")

    zeros: list[ZeroRange] = []
    kept: list[KeptRange] = list(keep)
    sha_before: dict[str, str] = {}
    sha_after: dict[str, str] = {}
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        for path in files:
            data = bytearray(path.read_bytes())
            sha_before[path.name] = hashlib.sha256(data).hexdigest()
            if path == source_dhd:
                zeros.extend(zero_except(data, 0, len(data), keep, path.name))
            else:
                zeros.extend(zero_except(data, 0, len(data), (), path.name))
            sha_after[path.name] = hashlib.sha256(data).hexdigest()
            (tmp_dir / path.name).write_bytes(data)
        _compare(before, evaluate(tmp_dir / source_dhd.name))
        dest_dir.mkdir(parents=True, exist_ok=True)
        for path in files:
            produced = tmp_dir / path.name
            target = dest_dir / path.name
            partial = target.with_name(target.name + ".tmp")
            shutil.copyfile(produced, partial)
            os.replace(partial, target)
            if xz:
                packed = target.with_name(target.name + ".xz")
                packed.write_bytes(lzma.compress(produced.read_bytes(), format=lzma.FORMAT_XZ, check=lzma.CHECK_CRC64, preset=9))
    return ScrubResult(tuple(zeros), tuple(kept), sha_before, sha_after)


def format_report(result: ScrubResult) -> str:
    """Report for ``scrub`` (contracts/cli.md)."""
    lines = []
    for name in result.sha256_before:
        lines.append(f"{name}:")
        for item in result.kept_ranges:
            if item.file == name:
                lines.append(f"  erhalten  ${item.start:08X}–${item.end:08X}  {item.what}")
        zero_bytes = 0
        for zero in result.zero_ranges:
            if zero.file == name:
                zero_bytes += zero.end - zero.start
                lines.append(f"  genullt   ${zero.start:08X}–${zero.end:08X}")
        lines.append(f"  genullt insgesamt: {zero_bytes} Byte")
        lines.append(f"  SHA-256 vorher:  {result.sha256_before[name]}")
        lines.append(f"  SHA-256 nachher: {result.sha256_after[name]}")
    lines.append("Auswertung vorher = nachher: ja")
    return "\n".join(lines)
