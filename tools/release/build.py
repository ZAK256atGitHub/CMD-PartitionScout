"""Build the Linux AppImage: ``python -m tools.release bauen`` (Spec 038, research R1, R3, R5, R6).

Steps: check (or with ``--installieren`` set up) the build environment, fetch
appimagetool and the AppImage runtime with fixed checksums, run PyInstaller
with packaging/cmd-partitionscout.spec, put the result into an AppDir with
desktop entry and icons, make the AppImage and write SHA256SUMS. Results:
``dist/pyinstaller/cmd-partitionscout/`` (checked by ``bestand_pruefen``) and
``dist/release/`` (uploaded by the workflow).
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.request
from dataclasses import dataclass
from importlib import metadata
from pathlib import Path
from typing import TextIO

from tools.release import notes
from tools.release.cli import ReleaseError, project_version

APP_NAME = "cmd-partitionscout"
ICON_SIZES = (16, 22, 24, 32, 48, 64, 128, 256, 512)
QT_DISTRIBUTIONS = ("PySide6_Essentials", "shiboken6")
# The full Qt for Python: much larger, not needed by the application (research R3).
UNWANTED_DISTRIBUTIONS = ("PySide6_Addons", "PySide6_WebEngine", "PySide6_Pdf")
CHECKSUM_FILE = "SHA256SUMS"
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

def make_appdir(frozen: Path, appdir: Path, desktop: Path, icons: Path) -> None:
    """AppDir after research R5: AppRun, desktop entry, icons in all sizes, the PyInstaller folder."""
    if appdir.exists():
        shutil.rmtree(appdir)
    target = appdir / "usr" / "lib" / APP_NAME
    shutil.copytree(frozen, target, symlinks=True)
    (appdir / "AppRun").symlink_to(f"usr/lib/{APP_NAME}/{APP_NAME}")
    shutil.copy2(desktop, appdir / desktop.name)
    applications = appdir / "usr" / "share" / "applications"
    applications.mkdir(parents=True)
    shutil.copy2(desktop, applications / desktop.name)
    hicolor = appdir / "usr" / "share" / "icons" / "hicolor"
    for size in ICON_SIZES:
        folder = hicolor / f"{size}x{size}" / "apps"
        folder.mkdir(parents=True)
        shutil.copy2(icons / f"app-icon-{size}.png", folder / f"{APP_NAME}.png")
    scalable = hicolor / "scalable" / "apps"
    scalable.mkdir(parents=True)
    shutil.copy2(icons / "app-icon.svg", scalable / f"{APP_NAME}.svg")
    shutil.copy2(icons / "app-icon-256.png", appdir / f"{APP_NAME}.png")
    (appdir / ".DirIcon").symlink_to(f"{APP_NAME}.png")


def make_appimage(appdir: Path, target: Path, tool: Path, runtime: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    # appimagetool is an AppImage itself; extract-and-run needs no FUSE on the build machine.
    env = {**os.environ, "ARCH": "x86_64", "APPIMAGE_EXTRACT_AND_RUN": "1"}
    _run([str(tool), "--no-appstream", "--runtime-file", str(runtime), str(appdir), str(target)],
         "appimagetool", env=env)


def write_checksums(folder: Path) -> Path:
    """SHA256SUMS in the format of ``sha256sum`` for every other file in ``folder``."""
    lines = [f"{sha256_of(path)}  {path.name}\n" for path in sorted(folder.iterdir())
             if path.is_file() and path.name != CHECKSUM_FILE]
    target = folder / CHECKSUM_FILE
    target.write_text("".join(lines), encoding="utf-8")
    return target


# --- whole build ------------------------------------------------------------------

def build(project: Path, *, install: bool, probe: bool, out: TextIO) -> Path:
    """The whole build; returns the AppImage."""
    paths = Paths(project)
    if install:
        install_environment(paths, out)
    problems = environment_problems(paths)
    if problems:
        hint = "" if install else (" Im Workflow richtet `bauen --installieren` sie ein; lokal eine frische venv "
                                   "anlegen und dort `python -m tools.release bauen --installieren` aufrufen.")
        raise ReleaseError("Bau-Umgebung passt nicht:\n  " + "\n  ".join(problems) + "\n" + hint)
    version = project_version(project)
    tool = fetch(APPIMAGETOOL, paths.tools, out)
    runtime = fetch(RUNTIME, paths.tools, out)
    print("PyInstaller …", file=out, flush=True)
    _run([sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--log-level", "WARN",
          "--distpath", str(paths.pyinstaller_dist), "--workpath", str(paths.pyinstaller_work), str(paths.spec)],
         "PyInstaller")
    make_appdir(paths.frozen, paths.appdir, paths.desktop, paths.icons)
    if paths.release.exists():
        shutil.rmtree(paths.release)
    target = paths.release / notes.appimage_name(version, probe)
    print(f"AppImage {target.name} …", file=out, flush=True)
    make_appimage(paths.appdir, target, tool, runtime)
    write_checksums(paths.release)
    size = target.stat().st_size / 2**20
    print(f"Fertig: {target} ({size:.0f} MiB)", file=out)
    return target
