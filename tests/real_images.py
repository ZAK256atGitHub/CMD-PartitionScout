"""Access to the real, scrubbed images under ``test_data/real/`` (Spec 021).

Standard library only; runs with Python 3.10. Contract: contracts/test-fixture.md.
The images are created with ``python -m tools.vice_testdata build``, never in pytest.
"""

from __future__ import annotations

import hashlib
import json
import lzma
import sys
from pathlib import Path
from typing import BinaryIO

REAL_DIR = Path(__file__).resolve().parent.parent / "test_data" / "real"
MANIFEST = REAL_DIR / "manifest.json"


def _manifest() -> dict:
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def scenario_names() -> list[str]:
    return sorted(_manifest()["scenarios"])


def manifest_entry(name: str) -> dict:
    return _manifest()["scenarios"][name]


def expected(name: str) -> dict:
    return json.loads((REAL_DIR / f"{name}.expected.json").read_text(encoding="utf-8"))


def lun_images(name: str) -> list[str]:
    """Names of the packed LUN files of a scenario (Spec 024), e.g. ``viele_luns.s10.xz``."""
    return [item["image"] for item in manifest_entry(name).get("lun_files", [])]


def expected_drive_starts(name: str) -> dict[tuple[int, int], int]:
    """Start blocks per ID/LUN from the table order (``c64.drives``) and the sizes from the scenario.

    The application places drives outside the table without gaps behind the
    end marker, in ID/LUN order (Spec 013). The value for the end marker is
    under the key ``None``.
    """
    values = expected(name)
    blocks = {(0, 0): manifest_entry(name)["size_bytes"] // 512}
    blocks.update({(d["id"], d["lun"]): d["size_bytes"] // 512 for d in values["scenario_values"]["drives"]})
    starts: dict = {}
    position = 0
    for scsi_id, lun in values["c64"]["drives"]:
        starts[(scsi_id, lun)] = position
        position += blocks[(scsi_id, lun)]
    starts[None] = position
    for key in sorted(set(blocks) - set(starts)):
        starts[key] = position
        position += blocks[key]
    return starts


_CHUNK = 1 << 16
_XZ_CHUNK = 1 << 20


def unpack(name: str, target_dir: Path, chunk_size: int = _XZ_CHUNK) -> Path:
    """Unpack the set of a scenario into ``target_dir`` and check every SHA-256.

    ``<name>.dhd.xz`` becomes ``<name>.dhd``, every LUN file ``<name>.s<ID><LUN>.xz``
    from ``lun_files`` becomes ``<name>.s<ID><LUN>`` in the same folder, as VICE and
    the application expect them (Spec 024, research R6). As a stream and sparse, so
    that even a set of 1.6 GB takes neither memory nor space in ``tmp_path``.
    Return the path of the DHD file.
    """
    entry = manifest_entry(name)
    target_dir = Path(target_dir)
    assert REAL_DIR.resolve() not in target_dir.resolve().parents and REAL_DIR.resolve() != target_dir.resolve(), (
        "unpack schreibt nie nach test_data/"
    )
    files = [(entry["image"], entry["sha256_scrubbed"], entry["size_bytes"])]
    files += [(item["image"], item["sha256_scrubbed"], item["size_bytes"]) for item in entry.get("lun_files", [])]
    for image, sha256, size in files:
        _unpack_file(REAL_DIR / image, target_dir / image[:-len(".xz")], sha256, size, chunk_size)
    return target_dir / f"{name}.dhd"


def _unpack_file(source: Path, target: Path, sha256: str, size: int, chunk_size: int) -> None:
    decompressor = lzma.LZMADecompressor(format=lzma.FORMAT_XZ)
    digest = hashlib.sha256()
    written = 0
    zero = bytes(_CHUNK)
    with source.open("rb") as reader, target.open("wb") as writer:
        _allow_holes(writer)
        while not decompressor.eof:
            packed = reader.read(chunk_size) if decompressor.needs_input else b""
            if decompressor.needs_input and not packed:
                raise AssertionError(f"{source.name}: xz-Datei ist abgeschnitten")
            data = decompressor.decompress(packed, max_length=chunk_size)
            digest.update(data)
            written += len(data)
            _write_sparse(writer, data, zero)
        writer.truncate(written)
    assert digest.hexdigest() == sha256, (
        f"{source.name}: SHA-256 {digest.hexdigest()} passt nicht zum Manifest ({sha256})"
    )
    assert written == size, f"{source.name}: Größe {written} statt {size}"


def _allow_holes(handle: BinaryIO) -> None:
    """Mark the file as sparse on Windows (NTFS); Linux leaves holes by itself.

    Only saves space and time, so a file system that refuses it is no error.
    """
    if sys.platform == "win32":
        import ctypes
        import msvcrt
        from ctypes import wintypes

        fsctl_set_sparse = 0x000900C4
        device_io_control = ctypes.WinDLL("kernel32").DeviceIoControl
        device_io_control.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPVOID, wintypes.DWORD,
                                      wintypes.LPVOID, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), wintypes.LPVOID]
        returned = wintypes.DWORD()
        device_io_control(msvcrt.get_osfhandle(handle.fileno()), fsctl_set_sparse, None, 0, None, 0,
                          ctypes.byref(returned), None)


def _write_sparse(handle, data: bytes, zero: bytes) -> None:
    """Write ``data`` and skip blocks of all zeros (Spec 023, research R7).

    The scrubbed images consist almost only of zeros. Without holes every
    unpacked 256 MiB image would take its full space in ``tmp_path``, and pytest
    keeps the folders of the last runs. The content when reading is the same.
    """
    view = memoryview(data)
    for start in range(0, len(data), _CHUNK):
        chunk = view[start:start + _CHUNK]
        if chunk == zero[:len(chunk)]:
            handle.seek(len(chunk), 1)
        else:
            handle.write(chunk)


def copy_sparse(source: Path, target: Path) -> Path:
    """Copy ``source`` to ``target`` and leave blocks of all zeros as holes (Spec 030, research R3).

    Like ``unpack``, so that copies of real images in ``tmp_path`` take hardly
    any space either; this matters most under mutmut, where many test sessions
    run in parallel. Never writes into ``test_data/``. Return ``target``.
    """
    source, target = Path(source), Path(target)
    assert REAL_DIR.parent.resolve() not in target.resolve().parents, "copy_sparse schreibt nie nach test_data/"
    zero = bytes(_CHUNK)
    size = 0
    with source.open("rb") as reader, target.open("wb") as writer:
        _allow_holes(writer)
        while data := reader.read(_XZ_CHUNK):
            size += len(data)
            _write_sparse(writer, data, zero)
        writer.truncate(size)
    return target
