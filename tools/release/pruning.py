"""Pruning of a PyInstaller package (Spec 038 research R9, Spec 040 research R5).

PyInstaller collects every library its dependency scan names, including the
dependencies of libraries that are never shipped. ``prune`` keeps only what
the roots (Python extension modules, the Python library, the wanted Qt
plugins) need directly or through other kept libraries. How the needed names
are read depends on the system: tools/release/elf.py and tools/release/pe.py.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from pathlib import Path, PurePosixPath, PureWindowsPath

TocEntry = tuple[str, str, str]     # (dest, source, kind) of a PyInstaller TOC


def linux_name(dest: str) -> str:
    return PurePosixPath(dest).name


def windows_name(dest: str) -> str:
    """File name for comparison; Windows ignores case and accepts both separators."""
    return PureWindowsPath(dest).name.lower()


def prune(binaries: Iterable[TocEntry], is_root: Callable[[str], bool], never_shipped: set[str],
          read_needed: Callable[[Path], list[str]], *, normalize: Callable[[str], str] = linux_name,
          keep_copies: bool = False) -> list[TocEntry]:
    """The entries of a PyInstaller TOC that the roots need; order kept.

    Without ``keep_copies`` the last entry of a name stands for all of them: on Linux the
    others are the same library behind a symbolic link. On Windows the C++ runtime lies next
    to both PySide6 and shiboken6, and every copy stays. ``never_shipped`` holds normalized names.
    """
    entries = list(binaries)
    by_name: dict[str, list[TocEntry]] = {}
    for entry in entries:
        copies = by_name.setdefault(normalize(entry[0]), [])
        if not keep_copies:
            copies.clear()
        copies.append(entry)
    todo = [dest for dest, _, _ in entries if is_root(dest)]
    kept: set[str] = set()
    while todo:
        dest = todo.pop()
        if dest in kept:
            continue
        kept.add(dest)
        copies = by_name[normalize(dest)]
        source = next((entry[1] for entry in copies if entry[0] == dest), copies[-1][1])
        for needed_name in read_needed(Path(source)):
            name = normalize(needed_name)
            if name not in never_shipped:
                todo += [entry[0] for entry in by_name.get(name, ())]
    return [entry for entry in entries if entry[0] in kept]
