"""The macOS package: choice of libraries and the DMG (Spec 042, contracts/macos-package.md)."""

from __future__ import annotations

import posixpath
import re
import shutil
import subprocess
import time
from collections.abc import Callable, Iterable
from pathlib import Path

from tools.release import macho
from tools.release.cli import ReleaseError
from tools.release.pruning import TocEntry, linux_name, prune

VOLUME_NAME = "CMD PartitionScout"
APP_FOLDER = f"{VOLUME_NAME}.app"
BUNDLE_IDENTIFIER = "io.github.zak256atgithub.cmd-partitionscout"
# The Qt libraries of PySide6 6.12 are built for it (research R2); also in notes.TARGETS.
MIN_MACOS = "14.4"
# Only the Qt plugins the application needs (research R5); libqpdf needs QtPdf of another package.
KEPT_PLUGINS = re.compile(
    r"/plugins/(platforms/libq(cocoa|offscreen)\.dylib|styles/|imageformats/(?!libqpdf\.dylib)|iconengines/)")
FRAMEWORK = re.compile(r"^(?:.*/)?[^/]+\.framework(?=/)")
# hdiutil sometimes fails with "Resource busy" on GitHub's runners (research R6).
DMG_ATTEMPTS = 5
DMG_PAUSE_SECONDS = 10


def is_root(dest: str) -> bool:
    """Binaries loaded by Python or Qt themselves; everything else is kept only if a root needs it."""
    path = "/" + dest
    if "/plugins/" in path:
        return KEPT_PLUGINS.search(path) is not None
    return dest.endswith(".abi3.so") or "lib-dynload/" in dest or linux_name(dest) == "Python"


def _framework(dest: str) -> str | None:
    match = FRAMEWORK.match(dest)
    return match.group(0) if match else None


def prune_toc(binaries: Iterable[TocEntry], datas: Iterable[TocEntry],
              read_needed: Callable[[Path], list[str]] = macho.needed) -> tuple[list[TocEntry], list[TocEntry]]:
    """Binaries and data files of the package (called by packaging/cmd-partitionscout.spec).

    PyInstaller lists the links and the Info.plist of every framework as data. They go
    together with their framework: half a framework makes the signature invalid.
    """
    entries = list(binaries)
    kept = prune(entries, is_root, set(), read_needed)
    kept_names = {dest for dest, _, _ in kept}
    dropped = {dest for dest, _, _ in entries} - kept_names
    frameworks = {_framework(dest) for dest in kept_names} - {None}

    def stays(entry: TocEntry) -> bool:
        dest, source, kind = entry
        if _framework(dest):
            return _framework(dest) in frameworks
        if kind != "SYMLINK":
            return True
        target = posixpath.normpath(posixpath.join(posixpath.dirname(dest), source))
        return target not in dropped and (_framework(target) is None or _framework(target) in frameworks)

    return kept, [entry for entry in datas if stays(entry)]


def check_architecture(app: Path, arch: str) -> None:
    """ReleaseError unless every program and library in ``app`` is built for ``arch`` only (FR-003)."""
    files = [path for path in sorted(app.rglob("*")) if path.is_file() and not path.is_symlink()
             and macho.is_macho(path)]
    if not files:
        raise ReleaseError(f"In {app.name} gibt es kein Programm.")
    wrong = [f"{path.relative_to(app).as_posix()} ({', '.join(found)})" for path in files
             if (found := macho.architectures(path)) != [arch]]
    if wrong:
        raise ReleaseError(f"Nicht nur für {arch} gebaut:\n  " + "\n  ".join(wrong))


def make_dmg(app: Path, target: Path, readme: Path) -> Path:
    """The DMG of contracts/macos-package.md: the app, a link to the folder for programs, the README."""
    staging = target.parent / f".{target.stem}.staging"
    if staging.exists():
        shutil.rmtree(staging)
    staging.mkdir(parents=True)
    try:
        shutil.copytree(app, staging / app.name, symlinks=True)
        (staging / "Applications").symlink_to("/Applications")
        shutil.copy2(readme, staging / readme.name)
        command = ["hdiutil", "create", "-volname", VOLUME_NAME, "-srcfolder", str(staging), "-fs", "HFS+",
                   "-format", "UDZO", "-ov", str(target)]
        for attempt in range(1, DMG_ATTEMPTS + 1):
            code = subprocess.run(command, check=False).returncode
            if code == 0:
                return target
            if attempt < DMG_ATTEMPTS:
                time.sleep(DMG_PAUSE_SECONDS)
    finally:
        shutil.rmtree(staging)
    raise ReleaseError(f"hdiutil ist {DMG_ATTEMPTS}-mal fehlgeschlagen (Exit-Code {code}).")
