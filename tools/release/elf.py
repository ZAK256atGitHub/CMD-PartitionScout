"""Direct dependencies of Linux libraries (Spec 038, research R9), for tools/release/pruning.py.

``needed`` reads ``DT_NEEDED`` from the ELF file itself (64-bit little endian,
as on x86_64 and aarch64), so no tool is needed.
"""

from __future__ import annotations

import struct
from pathlib import Path

PT_LOAD = 1
PT_DYNAMIC = 2
DT_NULL = 0
DT_NEEDED = 1
DT_STRTAB = 5


def needed(path: Path) -> list[str]:
    """Names in ``DT_NEEDED`` of an ELF file, in file order; empty for anything else."""
    data = path.read_bytes()
    if data[:4] != b"\x7fELF" or data[4] != 2 or data[5] != 1:
        return []
    phoff = struct.unpack_from("<Q", data, 0x20)[0]
    phentsize, phnum = struct.unpack_from("<HH", data, 0x36)
    loads: list[tuple[int, int, int]] = []          # (vaddr, offset, size)
    dynamic: tuple[int, int] | None = None          # (offset, size)
    for index in range(phnum):
        base = phoff + index * phentsize
        p_type = struct.unpack_from("<I", data, base)[0]
        p_offset, p_vaddr = struct.unpack_from("<QQ", data, base + 8)
        p_filesz = struct.unpack_from("<Q", data, base + 32)[0]
        if p_type == PT_LOAD:
            loads.append((p_vaddr, p_offset, p_filesz))
        elif p_type == PT_DYNAMIC:
            dynamic = (p_offset, p_filesz)
    if dynamic is None:
        return []
    entries: list[int] = []
    strtab = None
    offset, size = dynamic
    for position in range(offset, offset + size, 16):
        tag, value = struct.unpack_from("<qQ", data, position)
        if tag == DT_NULL:
            break
        if tag == DT_NEEDED:
            entries.append(value)
        elif tag == DT_STRTAB:
            strtab = value
    if strtab is None:
        return []
    table = next((off + strtab - vaddr for vaddr, off, filesz in loads if vaddr <= strtab < vaddr + filesz), None)
    if table is None:
        return []
    return [data[table + entry:data.index(b"\0", table + entry)].decode("utf-8", "replace") for entry in entries]
