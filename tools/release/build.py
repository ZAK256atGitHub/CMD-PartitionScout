"""Build the packages: ``python -m tools.release bauen`` (Spec 038 R1–R6, Spec 039 R3, R4, R6, Spec 040 R5, R9, Spec 042 R4, R6).

Steps on Linux: check (or with ``--installieren`` set up) the build environment, fetch
appimagetool and the AppImage runtime of the running architecture with fixed
checksums, run PyInstaller with packaging/cmd-partitionscout.spec, put the
result into an AppDir with desktop entry and icons, make the AppImage and the
tar.gz archive. On Windows PyInstaller's folder goes into a ZIP
(tools/release/windows.py), on macOS PyInstaller's app goes into a DMG
(tools/release/macos.py). Results: ``dist/pyinstaller/cmd-partitionscout/`` and
``dist/release/`` (uploaded by the workflow). SHA256SUMS over the packages of
all architectures is written by ``pruefsummen`` when the release is published.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import urllib.request
from dataclasses import dataclass
from importlib import metadata
from pathlib import Path
from typing import TextIO

from tools.release import macos, notes, windows
from tools.release.cli import ReleaseError, project_version

APP_NAME = "cmd-partitionscout"
ICON_SIZES = (16, 22, 24, 32, 48, 64, 128, 256, 512)
QT_DISTRIBUTIONS = ("PySide6_Essentials", "shiboken6")
# The full Qt for Python: much larger, not needed by the application (research R3).
UNWANTED_DISTRIBUTIONS = ("PySide6_Addons", "PySide6_WebEngine", "PySide6_Pdf")
CHECKSUM_FILE = "SHA256SUMS"
MENU_SCRIPT = "install-menu-entry.sh"
ARCHIVE_README = "README.txt"
VERSION_LIKE = re.compile(r"^\d+(\.\d+)+$")


@dataclass(frozen=True)
class Download:
    """A build tool fetched from GitHub with a fixed checksum (research R5, T002)."""

    name: str
    url: str
    sha256: str


APPIMAGETOOL = Download(
    "appimagetool-1.9.1-x86_64.AppImage",
    "https://github.com/AppImage/appimagetool/releases/download/1.9.1/appimagetool-x86_64.AppImage",
    "ed4ce84f0d9caff66f50bcca6ff6f35aae54ce8135408b3fa33abfc3cb384eb0",
)
# appimagetool would otherwise fetch the moving "continuous" runtime itself.
RUNTIME = Download(
    "runtime-20251108-x86_64",
    "https://github.com/AppImage/type2-runtime/releases/download/20251108/runtime-x86_64",
    "2fca8b443c92510f1483a883f60061ad09b46b978b2631c807cd873a47ec260d",
)
APPIMAGETOOL_AARCH64 = Download(
    "appimagetool-1.9.1-aarch64.AppImage",
    "https://github.com/AppImage/appimagetool/releases/download/1.9.1/appimagetool-aarch64.AppImage",
    "f0837e7448a0c1e4e650a93bb3e85802546e60654ef287576f46c71c126a9158",
)
RUNTIME_AARCH64 = Download(
    "runtime-20251108-aarch64",
    "https://github.com/AppImage/type2-runtime/releases/download/20251108/runtime-aarch64",
    "00cbdfcf917cc6c0ff6d3347d59e0ca1f7f45a6df1a428a0d6d8a78664d87444",
)
# appimagetool and runtime per architecture (data-model.md BuildTools); no cross builds.
TOOLS: dict[str, tuple[Download, Download]] = {
    "x86_64": (APPIMAGETOOL, RUNTIME),
    "aarch64": (APPIMAGETOOL_AARCH64, RUNTIME_AARCH64),
}


def tools_for(machine: str) -> tuple[Download, Download]:
    """appimagetool and runtime for ``machine``; ReleaseError for an unsupported architecture."""
    try:
        return TOOLS[machine]
    except KeyError as error:
        raise ReleaseError(f"Architektur „{machine}“ wird nicht unterstützt (nur {', '.join(TOOLS)}).") from error


@dataclass(frozen=True)
class Paths:
    project: Path

    @property
    def spec(self) -> Path:
        return self.project / "packaging" / "cmd-partitionscout.spec"

    @property
    def desktop(self) -> Path:
        return self.project / "packaging" / "linux" / f"{APP_NAME}.desktop"

    @property
    def icons(self) -> Path:
        return self.project / "src" / "cmd_partitionscout" / "icons"

    @property
    def menu_script(self) -> Path:
        return self.project / "packaging" / "linux" / MENU_SCRIPT

    @property
    def archive_readme(self) -> Path:
        return self.project / "packaging" / "linux" / ARCHIVE_README

    @property
    def windows_readme(self) -> Path:
        return self.project / "packaging" / "windows" / ARCHIVE_README

    @property
    def macos_readme(self) -> Path:
        return self.project / "packaging" / "macos" / ARCHIVE_README

    @property
    def build_requirements(self) -> Path:
        return self.project / "packaging" / "requirements-build.txt"

    @property
    def lock_file(self) -> Path:
        return self.project / "requirements-lock.txt"

    @property
    def tools(self) -> Path:
        return self.project / "build" / "tools"

    @property
    def pyinstaller_work(self) -> Path:
        return self.project / "build" / "pyinstaller"

    @property
    def appdir(self) -> Path:
        return self.project / "build" / "appdir"

    @property
    def pyinstaller_dist(self) -> Path:
        return self.project / "dist" / "pyinstaller"

    @property
    def frozen(self) -> Path:
        return self.pyinstaller_dist / APP_NAME

    @property
    def app(self) -> Path:
        return self.pyinstaller_dist / macos.APP_FOLDER

    @property
    def release(self) -> Path:
        return self.project / "dist" / "release"


# --- build environment (research R3) ------------------------------------------

def pinned_versions(text: str, names: tuple[str, ...]) -> dict[str, str]:
    """``name==version`` lines of a requirements file for the given names (case and -/_ ignored)."""
    wanted = {_normal(name): name for name in names}
    found = {}
    for line in text.splitlines():
        match = re.match(r"^\s*([A-Za-z0-9_.-]+)==([^\s#;]+)", line)
        if match and _normal(match.group(1)) in wanted:
            found[wanted[_normal(match.group(1))]] = match.group(2)
    missing = [name for name in names if name not in found]
    if missing:
        raise ReleaseError(f"Keine feste Version für {', '.join(missing)} gefunden.")
    return found


def _normal(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def _installed(name: str) -> str | None:
    try:
        return metadata.version(name)
    except metadata.PackageNotFoundError:
        return None


def _is_editable(name: str) -> bool:
    try:
        text = metadata.distribution(name).read_text("direct_url.json")
    except metadata.PackageNotFoundError:
        return False
    if not text:
        return False
    return bool(json.loads(text).get("dir_info", {}).get("editable"))


def environment_problems(paths: Paths) -> list[str]:
    """What differs from the build environment of contracts/release-workflow.md (``bauen``)."""
    problems = []
    qt = pinned_versions(paths.lock_file.read_text(encoding="utf-8"), QT_DISTRIBUTIONS)
    tools = pinned_versions(paths.build_requirements.read_text(encoding="utf-8"), ("pyinstaller",))
    for name, version in {**qt, **tools}.items():
        installed = _installed(name)
        if installed != version:
            problems.append(f"{name} {version} nötig, installiert: {installed or 'nicht installiert'}")
    for name in UNWANTED_DISTRIBUTIONS:
        if _installed(name):
            problems.append(f"{name} ist installiert; der Bau braucht nur PySide6_Essentials (frische venv nutzen)")
    version = project_version(paths.project)
    if _installed(APP_NAME) != version:
        problems.append(f"{APP_NAME} {version} ist nicht installiert")
    elif _is_editable(APP_NAME):
        problems.append(f"{APP_NAME} ist editierbar installiert; für den Bau: pip install --no-deps .")
    return problems


def install_environment(paths: Paths, out: TextIO) -> None:
    """Set up the build environment with pip (``--installieren``, used by the workflow)."""
    qt = pinned_versions(paths.lock_file.read_text(encoding="utf-8"), QT_DISTRIBUTIONS)
    pip = [sys.executable, "-m", "pip", "install", "--disable-pip-version-check"]
    steps = [
        [*pip, "--no-deps", *(f"{name}=={version}" for name, version in qt.items())],
        [*pip, "-r", str(paths.build_requirements)],
        [*pip, "--no-deps", str(paths.project)],
    ]
    for command in steps:
        print(f"Bau-Umgebung: {' '.join(command[3:])}", file=out, flush=True)
        _run(command, "Einrichten der Bau-Umgebung")


def _run(command: list[str], what: str, env: dict[str, str] | None = None) -> None:
    result = subprocess.run(command, env=env, check=False)
    if result.returncode != 0:
        raise ReleaseError(f"{what} ist fehlgeschlagen (Exit-Code {result.returncode}).")


# --- downloads ------------------------------------------------------------------

def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def fetch(download: Download, folder: Path, out: TextIO) -> Path:
    """The tool in ``folder``, downloaded if missing; the checksum is checked every time."""
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / download.name
    if not path.exists():
        print(f"Lade {download.url}", file=out, flush=True)
        partial = path.with_suffix(".part")
        with urllib.request.urlopen(download.url, timeout=120) as response, partial.open("wb") as file:
            shutil.copyfileobj(response, file)
        partial.replace(path)
    actual = sha256_of(path)
    if actual != download.sha256:
        path.unlink()
        raise ReleaseError(f"Prüfsumme von {download.name} stimmt nicht (erwartet {download.sha256}, "
                           f"erhalten {actual}); Datei gelöscht.")
    path.chmod(0o755)
    return path


# --- AppDir, AppImage, checksums --------------------------------------------------

def write_share(share: Path, desktop: Path, icons: Path) -> None:
    """``applications/`` with the desktop entry and ``icons/hicolor/`` in all sizes (AppDir and archive)."""
    applications = share / "applications"
    applications.mkdir(parents=True)
    shutil.copy2(desktop, applications / desktop.name)
    hicolor = share / "icons" / "hicolor"
    for size in ICON_SIZES:
        folder = hicolor / f"{size}x{size}" / "apps"
        folder.mkdir(parents=True)
        shutil.copy2(icons / f"app-icon-{size}.png", folder / f"{APP_NAME}.png")
    scalable = hicolor / "scalable" / "apps"
    scalable.mkdir(parents=True)
    shutil.copy2(icons / "app-icon.svg", scalable / f"{APP_NAME}.svg")


def make_appdir(frozen: Path, appdir: Path, desktop: Path, icons: Path) -> None:
    """AppDir after research R5: AppRun, desktop entry, icons in all sizes, the PyInstaller folder."""
    if appdir.exists():
        shutil.rmtree(appdir)
    target = appdir / "usr" / "lib" / APP_NAME
    shutil.copytree(frozen, target, symlinks=True)
    (appdir / "AppRun").symlink_to(f"usr/lib/{APP_NAME}/{APP_NAME}")
    shutil.copy2(desktop, appdir / desktop.name)
    write_share(appdir / "usr" / "share", desktop, icons)
    shutil.copy2(icons / "app-icon-256.png", appdir / f"{APP_NAME}.png")
    (appdir / ".DirIcon").symlink_to(f"{APP_NAME}.png")


def make_appimage(appdir: Path, target: Path, tool: Path, runtime: Path, machine: str) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    # appimagetool is an AppImage itself; extract-and-run needs no FUSE on the build machine.
    env = {**os.environ, "ARCH": machine, "APPIMAGE_EXTRACT_AND_RUN": "1"}
    _run([str(tool), "--no-appstream", "--runtime-file", str(runtime), str(appdir), str(target)],
         "appimagetool", env=env)


def _owned_by_root(info: tarfile.TarInfo) -> tarfile.TarInfo:
    """Root as owner without names; no write permission for group and others (umask of the build machine)."""
    info.uid = info.gid = 0
    info.uname = info.gname = ""
    info.mode &= ~0o022
    return info


def make_archive(frozen: Path, target: Path, *, desktop: Path, icons: Path, script: Path, readme: Path) -> Path:
    """The tar.gz of contracts/archive.md: one top folder named like ``target`` without ``.tar.gz``.

    Modes and symbolic links come from the build; owners are root without names.
    """
    top = target.name.removesuffix(".tar.gz")
    staging = target.parent / f".{top}.staging"
    if staging.exists():
        shutil.rmtree(staging)
    folder = staging / top
    shutil.copytree(frozen, folder, symlinks=True)
    shutil.copy2(script, folder / script.name)
    (folder / script.name).chmod(0o755)
    shutil.copy2(readme, folder / readme.name)
    (folder / readme.name).chmod(0o644)
    write_share(folder / "share", desktop, icons)
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        with tarfile.open(target, "w:gz", compresslevel=9) as archive:
            archive.add(folder, arcname=top, filter=_owned_by_root)
    finally:
        shutil.rmtree(staging)
    return target


def write_checksums(folder: Path) -> Path:
    """SHA256SUMS in the format of ``sha256sum`` for every other file in ``folder``."""
    lines = [f"{sha256_of(path)}  {path.name}\n" for path in sorted(folder.iterdir())
             if path.is_file() and path.name != CHECKSUM_FILE]
    target = folder / CHECKSUM_FILE
    target.write_text("".join(lines), encoding="utf-8", newline="\n")   # sha256sum -c needs LF
    return target


# --- whole build ------------------------------------------------------------------

def _run_pyinstaller(paths: Paths, out: TextIO) -> None:
    # The variable only matters on macOS: an app that could not be signed must not be published.
    print("PyInstaller …", file=out, flush=True)
    _run([sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--log-level", "WARN",
          "--distpath", str(paths.pyinstaller_dist), "--workpath", str(paths.pyinstaller_work), str(paths.spec)],
         "PyInstaller", env={**os.environ, "PYINSTALLER_STRICT_BUNDLE_CODESIGN_ERROR": "1"})


def _clear_release(paths: Paths) -> None:
    if paths.release.exists():
        shutil.rmtree(paths.release)


def _build_linux(paths: Paths, version: str, machine: str, probe: bool, out: TextIO) -> list[Path]:
    tool_download, runtime_download = tools_for(machine)
    tool = fetch(tool_download, paths.tools, out)
    runtime = fetch(runtime_download, paths.tools, out)
    _run_pyinstaller(paths, out)
    make_appdir(paths.frozen, paths.appdir, paths.desktop, paths.icons)
    _clear_release(paths)
    appimage = paths.release / notes.appimage_name(version, machine, probe)
    print(f"AppImage {appimage.name} …", file=out, flush=True)
    make_appimage(paths.appdir, appimage, tool, runtime, machine)
    archive = paths.release / notes.archive_name(version, machine, probe)
    print(f"Archiv {archive.name} …", file=out, flush=True)
    make_archive(paths.frozen, archive, desktop=paths.desktop, icons=paths.icons,
                 script=paths.menu_script, readme=paths.archive_readme)
    return [appimage, archive]


def _build_windows(paths: Paths, version: str, arch: str, probe: bool, out: TextIO) -> list[Path]:
    _run_pyinstaller(paths, out)
    windows.check_architecture(paths.frozen / f"{APP_NAME}.exe", arch)
    _clear_release(paths)
    target = paths.release / notes.zip_name(version, arch, probe)
    print(f"ZIP {target.name} …", file=out, flush=True)
    return [windows.make_zip(paths.frozen, target, paths.windows_readme)]


def _build_macos(paths: Paths, version: str, arch: str, probe: bool, out: TextIO) -> list[Path]:
    _run_pyinstaller(paths, out)
    macos.check_architecture(paths.app, arch)
    _clear_release(paths)
    target = paths.release / notes.dmg_name(version, arch, probe)
    print(f"DMG {target.name} …", file=out, flush=True)
    return [macos.make_dmg(paths.app, target, paths.macos_readme)]


def build(project: Path, *, install: bool, probe: bool, out: TextIO) -> list[Path]:
    """The whole build for the running system and architecture; returns the packages."""
    try:
        target = notes.current_target()
    except ValueError as error:
        raise ReleaseError(str(error)) from error
    paths = Paths(project)
    if install:
        install_environment(paths, out)
    problems = environment_problems(paths)
    if problems:
        hint = "" if install else (" Im Workflow richtet `bauen --installieren` sie ein; lokal eine frische venv "
                                   "anlegen und dort `python -m tools.release bauen --installieren` aufrufen.")
        raise ReleaseError("Bau-Umgebung passt nicht:\n  " + "\n  ".join(problems) + "\n" + hint)
    version = project_version(project)
    build_target = {notes.LINUX: _build_linux, notes.WINDOWS: _build_windows, notes.MACOS: _build_macos}[target.system]
    packages = build_target(paths, version, target.arch, probe, out)
    for path in packages:
        print(f"Fertig: {path} ({path.stat().st_size / 2**20:.0f} MiB)", file=out)
    return packages
