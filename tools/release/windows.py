"""The Windows package: choice of libraries and the ZIP (Spec 040, contracts/windows-package.md)."""

from __future__ import annotations

import re
import zipfile
from collections.abc import Callable, Iterable
from pathlib import Path

from tools.release import pe
from tools.release.cli import ReleaseError
from tools.release.pruning import TocEntry, prune, windows_name

# Only the Qt plugins the application needs (research R5); qpdf would bring Qt6Pdf along.
KEPT_PLUGINS = re.compile(
    r"/plugins/(platforms/q(windows|offscreen)\.dll|styles/|imageformats/(?!qpdf\.dll)|iconengines/)")
PYTHON_LIBRARY = re.compile(r"^python3\d*\.dll$")
# Software OpenGL (20 MB): the application uses widgets without OpenGL. The Universal C
# Runtime belongs to Windows 10 and later, and Windows prefers its own copy anyway.
NEVER_SHIPPED = {"opengl32sw.dll", "ucrtbase.dll"}
SYSTEM_PREFIX = "api-ms-win-"
# With a usual download folder this stays below the limit of 260 characters (research R9).
MAX_PATH_LENGTH = 160


def is_root(dest: str) -> bool:
    """Binaries loaded by Python or Qt themselves; everything else is kept only if a root needs it."""
    path = "/" + dest.replace("\\", "/").lower()
    if "/plugins/" in path:
        return KEPT_PLUGINS.search(path) is not None
    return path.endswith(".pyd") or PYTHON_LIBRARY.match(windows_name(dest)) is not None


def prune_binaries(binaries: Iterable[TocEntry],
                   read_needed: Callable[[Path], list[str]] = pe.needed) -> list[TocEntry]:
    """The binaries of the package (called by packaging/cmd-partitionscout.spec)."""
    entries = list(binaries)
    names = {windows_name(dest) for dest, _, _ in entries}
    never_shipped = NEVER_SHIPPED | {name for name in names if name.startswith(SYSTEM_PREFIX)}
    return prune(entries, is_root, never_shipped, read_needed, normalize=windows_name, keep_copies=True)


def check_architecture(program: Path, arch: str) -> None:
    """ReleaseError if the start program is not built for ``arch`` (FR-003)."""
    try:
        found = pe.architecture(program)
    except (ValueError, OSError) as error:
        raise ReleaseError(f"Architektur von {program.name} nicht lesbar: {error}") from error
    if found != arch:
        raise ReleaseError(f"{program.name} ist für {found} gebaut, das Paket ist für {arch}.")


def make_zip(frozen: Path, target: Path, readme: Path) -> Path:
    """The ZIP: one top folder named like ``target``, the PyInstaller folder and the README in it."""
    top = target.stem if target.suffix == ".zip" else target.name
    files = {path.relative_to(frozen).as_posix(): path for path in frozen.rglob("*") if path.is_file()}
    if readme.name in files:
        raise ReleaseError(f"{readme.name} gibt es schon im PyInstaller-Ordner.")
    files[readme.name] = readme
    too_long = [name for name in files if len(f"{top}/{name}") > MAX_PATH_LENGTH]
    if too_long:
        raise ReleaseError(f"Pfade im ZIP länger als {MAX_PATH_LENGTH} Zeichen: {', '.join(sorted(too_long))}")
    target.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name in sorted(files):
            archive.write(files[name], f"{top}/{name}")
    return target
