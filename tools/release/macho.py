"""Architectures and loaded libraries of macOS files (Spec 042, research R5, FR-003).

The counterpart of tools/release/elf.py and tools/release/pe.py. Only the standard
library, so that the choice of libraries can be tested without a Mac.
"""

from __future__ import annotations

import struct
from collections.abc import Iterator
from pathlib import Path

# CPU types of the Mach-O header, named like notes.Target.arch.
CPU_TYPES = {0x01000007: "x64", 0x0100000C: "arm64"}
FAT_MAGIC = b"\xca\xfe\xba\xbe"         # several architectures in one file (universal2)
THIN_MAGIC = b"\xcf\xfa\xed\xfe"        # one 64-bit architecture, little endian
# Java class files start like universal files; there the next number is a version of 45 or more.
MAX_FAT_SLICES = 16
LOAD_COMMANDS_START = 32
# LC_LOAD_DYLIB, LC_LOAD_WEAK_DYLIB, LC_REEXPORT_DYLIB, LC_LOAD_UPWARD_DYLIB without the flag LC_REQ_DYLD.
LOAD_DYLIB = {0x0C, 0x18, 0x1F, 0x23}
LC_REQ_DYLD = 0x80000000


def _slices(data: bytes) -> list[int]:
    """Where the parts for each architecture begin; empty for any other file."""
    if data[:4] == THIN_MAGIC:
        return [0]
    if data[:4] == FAT_MAGIC and len(data) >= 8:
        count = struct.unpack_from(">I", data, 4)[0]
        if count <= MAX_FAT_SLICES:
            return [struct.unpack_from(">I", data, 8 + 20 * index + 8)[0] for index in range(count)]
    return []


def _libraries(data: bytes, start: int) -> Iterator[str]:
    count = struct.unpack_from("<I", data, start + 16)[0]
    position = start + LOAD_COMMANDS_START
    for _ in range(count):
        command, size = struct.unpack_from("<2I", data, position)
        if command & ~LC_REQ_DYLD in LOAD_DYLIB:
            name = position + struct.unpack_from("<I", data, position + 8)[0]
            yield data[name:position + size].split(b"\0", 1)[0].decode("utf-8", "replace")
        position += size


def is_macho(path: Path) -> bool:
    with path.open("rb") as file:
        head = file.read(8)
    return head[:4] == THIN_MAGIC or (
        head[:4] == FAT_MAGIC and len(head) == 8 and struct.unpack_from(">I", head, 4)[0] <= MAX_FAT_SLICES)


def needed(path: Path) -> list[str]:
    """Paths of the loaded libraries as written in the file, for all architectures, each once."""
    data = path.read_bytes()
    return list(dict.fromkeys(name for start in _slices(data) for name in _libraries(data, start)))


def architectures(path: Path) -> list[str]:
    """``x64`` and ``arm64`` as far as the file has them; any other CPU type as a hex number."""
    data = path.read_bytes()
    types = [struct.unpack_from("<I", data, start + 4)[0] for start in _slices(data)]
    if not types:
        raise ValueError(f"{path.name} ist keine Mach-O-Datei.")
    return [CPU_TYPES.get(number, hex(number)) for number in types]
