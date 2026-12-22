"""Direct dependencies of Linux libraries and pruning of a PyInstaller package (Spec 038, research R9).

PyInstaller collects every library that ``ldd`` names, including the
dependencies of libraries that are never shipped. ``prune`` keeps only what
the roots (Python extension modules, libpython, the wanted Qt plugins) need
directly or through other kept libraries. ``needed`` reads ``DT_NEEDED`` from
the ELF file itself (64-bit little endian, as on x86_64 and aarch64), so no
tool is needed.
"""

from __future__ import annotations

import struct
from collections.abc import Callable, Iterable
from pathlib import Path, PurePosixPath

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


def prune(binaries: Iterable[tuple[str, str, str]], is_root: Callable[[str], bool], never_shipped: set[str],
          read_needed: Callable[[Path], list[str]] = needed) -> list[tuple[str, str, str]]:
    """The entries of a PyInstaller TOC (dest, source, kind) that the roots need; order kept."""
    entries = list(binaries)
    by_name = {PurePosixPath(dest).name: (dest, source) for dest, source, _ in entries}
    todo = [dest for dest, _, _ in entries if is_root(dest)]
    kept: set[str] = set()
    while todo:
        dest = todo.pop()
        if dest in kept:
            continue
        kept.add(dest)
        for name in read_needed(Path(by_name[PurePosixPath(dest).name][1])):
            if name in by_name and name not in never_shipped:
                todo.append(by_name[name][0])
    return [entry for entry in entries if entry[0] in kept]
