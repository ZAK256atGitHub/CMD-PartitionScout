"""Inventory of the shipped components: ``python -m tools.release bestand_pruefen`` (Spec 038, research R9).

packaging/licenses/inventory.json lists every component the package ships,
with license, source and license text (contracts/inventory.md). The same file
feeds the "Lizenzen" tab of the packaged application. The check goes through
every library of a PyInstaller folder: each one must match a pattern of the
list, the Qt version must be the one qt-third-party.txt was written for, and
the Qt platform plugins of the system must be there. Every entry names the
systems it applies to (Spec 040); a check uses only those of one system.
"""

from __future__ import annotations

import json
import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, TextIO

from tools.release import qt_notices

INVENTORY = Path("packaging") / "licenses" / "inventory.json"
PLACEHOLDERS = ("{python}", "{qt}")
# Same plugins as cmd_partitionscout.self_test.PLATFORM_PLUGINS (a test keeps them in step).
PLATFORM_PLUGINS: dict[str, dict[str, str]] = {
    "linux": {"xcb": "libqxcb.so", "wayland": "libqwayland*.so"},
    "windows": {"windows": "qwindows.dll"},
    "macos": {"cocoa": "libqcocoa.dylib"},
}
PLATFORMS_DIR = {
    "linux": "_internal/PySide6/Qt/plugins/platforms",
    "windows": "_internal/PySide6/plugins/platforms",
    "macos": "Contents/Frameworks/PySide6/Qt/plugins/platforms",
}
# Where the metadata of the Python packages lie: PyInstaller's folder, or the app on macOS.
METADATA_DIRS = ("_internal", "Contents/Resources")
SYSTEMS = tuple(PLATFORM_PLUGINS)
LIBRARY = re.compile(r"\.so(\.\d+)*$|\.(dll|pyd|exe|dylib)$", re.IGNORECASE)
# On Windows os.access reports every file as executable; the endings above decide there.
HAS_EXECUTABLE_BIT = os.name != "nt"
QT_CORE_FILE = re.compile(r"^libQt6Core\.so\.(\d+\.\d+\.\d+)$")


@dataclass(frozen=True)
class InventoryEntry:
    """One shipped component (data-model.md InventoryEntry)."""

    name: str
    version: str
    license_name: str
    source_url: str
    text_file: str
    files: tuple[str, ...]
    shown: bool
    systems: tuple[str, ...]


@dataclass(frozen=True)
class Inventory:
    qt_version: str
    entries: tuple[InventoryEntry, ...]

    def for_system(self, system: str) -> Inventory:
        """Only the entries of one system."""
        return Inventory(self.qt_version, tuple(entry for entry in self.entries if system in entry.systems))


@dataclass
class FolderCheck:
    """Result of ``check_folder`` (data-model.md Bestandsprüfung)."""

    files: int = 0
    uncovered: list[str] = field(default_factory=list)
    qt_mismatch: str | None = None
    missing_platforms: list[str] = field(default_factory=list)
    unused_patterns: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not (self.uncovered or self.qt_mismatch or self.missing_platforms)


# --- loading and checking the list ----------------------------------------------

def _entry(data: Any, index: int) -> InventoryEntry:
    where = f"Eintrag {index + 1}"
    if not isinstance(data, dict):
        raise ValueError(f"Bestandsliste: {where} ist kein Objekt.")
    for key in ("name", "version", "license_name", "source_url", "text_file"):
        if not isinstance(data.get(key), str):
            raise ValueError(f"Bestandsliste: {where} – Feld „{key}“ fehlt oder ist kein Text.")
    if not isinstance(data.get("shown"), bool):
        raise ValueError(f"Bestandsliste: {where} – Feld „shown“ fehlt oder ist nicht true/false.")
    files = data.get("files")
    if not isinstance(files, list) or not all(isinstance(item, str) for item in files):
        raise ValueError(f"Bestandsliste: {where} – Feld „files“ muss eine Liste von Mustern sein.")
    systems = data.get("systems")
    if not isinstance(systems, list) or not systems or not all(item in SYSTEMS for item in systems) \
            or len(set(systems)) != len(systems):
        raise ValueError(f"Bestandsliste: {where} – Feld „systems“ muss Systeme aus {', '.join(SYSTEMS)} nennen.")
    return InventoryEntry(data["name"], data["version"], data["license_name"], data["source_url"],
                          data["text_file"], tuple(files), data["shown"], tuple(systems))


def parse(data: Any) -> Inventory:
    """The list from its JSON data, with the rules of contracts/inventory.md that need no files."""
    if not isinstance(data, dict) or not isinstance(data.get("components"), list):
        raise ValueError("Bestandsliste: es fehlt „components“.")
    qt_version = data.get("qt_version_of_third_party_text")
    if not isinstance(qt_version, str) or not qt_version:
        raise ValueError("Bestandsliste: es fehlt „qt_version_of_third_party_text“.")
    entries = tuple(_entry(item, index) for index, item in enumerate(data["components"]))
    for system in SYSTEMS:
        names = [entry.name for entry in entries if system in entry.systems]
        doubled = sorted({name for name in names if names.count(name) > 1})
        if doubled:
            raise ValueError(f"Bestandsliste: Name für {system} mehrfach vergeben: {', '.join(doubled)}")
    for entry in entries:
        if not entry.name.strip():
            raise ValueError("Bestandsliste: ein Eintrag hat keinen Namen.")
        if not entry.source_url.startswith("https://"):
            raise ValueError(f"Bestandsliste: {entry.name} – Bezugsquelle muss mit https:// beginnen.")
        if entry.shown == (entry.text_file == ""):
            raise ValueError(f"Bestandsliste: {entry.name} – text_file ist Pflicht genau bei shown: true.")
        braces = re.findall(r"\{[^}]*\}", entry.version)
        if any(item not in PLACEHOLDERS for item in braces):
            raise ValueError(f"Bestandsliste: {entry.name} – unbekannter Platzhalter in „{entry.version}“.")
    return Inventory(qt_version, entries)


def load(path: Path) -> Inventory:
    return parse(json.loads(path.read_text(encoding="utf-8")))


def missing_texts(inventory: Inventory, folder: Path) -> list[str]:
    """Text files of shown entries that are missing or not UTF-8."""
    problems = []
    for entry in inventory.entries:
        if not entry.shown:
            continue
        try:
            if not (folder / entry.text_file).read_text(encoding="utf-8").strip():
                problems.append(f"{entry.text_file} ist leer")
        except FileNotFoundError:
            problems.append(f"{entry.text_file} fehlt")
        except UnicodeDecodeError:
            problems.append(f"{entry.text_file} ist kein UTF-8")
    return problems


# --- checking a PyInstaller folder -------------------------------------------------

def glob_regex(pattern: str, ignore_case: bool = False) -> re.Pattern[str]:
    """``*`` within one folder, ``**/`` over any number of folders, ``?`` one character."""
    parts = []
    index = 0
    while index < len(pattern):
        if pattern.startswith("**/", index):
            parts.append("(?:.*/)?")
            index += 3
        elif pattern[index] == "*":
            parts.append("[^/]*")
            index += 1
        elif pattern[index] == "?":
            parts.append("[^/]")
            index += 1
        else:
            parts.append(re.escape(pattern[index]))
            index += 1
    return re.compile("^" + "".join(parts) + "$", re.IGNORECASE if ignore_case else 0)


def shipped_files(folder: Path) -> list[str]:
    """Libraries and executable files of the folder, relative with ``/``."""
    found = []
    for path in sorted(folder.rglob("*")):
        if not path.is_file() or path.is_symlink():
            continue
        relative = path.relative_to(folder).as_posix()
        executable = HAS_EXECUTABLE_BIT and os.access(path, os.X_OK) and path.suffix not in (".py", ".pyc", ".txt")
        if LIBRARY.search(path.name) or executable:
            found.append(relative)
    return found


def qt_version_in(folder: Path) -> str | None:
    """Qt version of the package: metadata of PySide6_Essentials, else the file name of libQt6Core."""
    for info in sorted(info for name in METADATA_DIRS for info in (folder / name).glob("*.dist-info")):
        if info.name.lower().startswith("pyside6_essentials-"):
            metadata = info / "METADATA"
            if metadata.is_file():
                for line in metadata.read_text(encoding="utf-8", errors="replace").splitlines():
                    if line.startswith("Version:"):
                        return line.split(":", 1)[1].strip()
    for path in folder.rglob("libQt6Core.so.*"):
        match = QT_CORE_FILE.match(path.name)
        if match:
            return match.group(1)
    return None


def check_folder(folder: Path, inventory: Inventory, system: str) -> FolderCheck:
    """Compare the folder with the entries of ``system``; Windows file names ignore case."""
    result = FolderCheck()
    files = shipped_files(folder)
    result.files = len(files)
    patterns = [(pattern, glob_regex(pattern, ignore_case=system == "windows"))
                for entry in inventory.for_system(system).entries for pattern in entry.files]
    used: set[str] = set()
    for relative in files:
        hits = [pattern for pattern, regex in patterns if regex.match(relative)]
        used.update(hits)
        if not hits:
            result.uncovered.append(relative)
    result.unused_patterns = [pattern for pattern, _ in patterns if pattern not in used]
    version = qt_version_in(folder)
    if version is None:
        result.qt_mismatch = "Qt-Version im Paket nicht ermittelbar."
    elif version != inventory.qt_version:
        result.qt_mismatch = (f"Qt im Paket ist {version}, qt-third-party.txt wurde für {inventory.qt_version} "
                              "erzeugt; mit python -m tools.release qt_hinweise neu erzeugen.")
    platforms = folder / PLATFORMS_DIR[system]
    result.missing_platforms = [name for name, pattern in PLATFORM_PLUGINS[system].items()
                                if not any(platforms.glob(pattern))]
    return result


def _annotate(problems: list[str], result: FolderCheck) -> None:
    """On GitHub Actions, repeat the failure as an error annotation.

    Annotations can be read without signing in, the job log cannot.
    """
    if os.environ.get("GITHUB_ACTIONS") != "true":
        return
    lines = [*problems]
    lines += [f"ohne Eintrag: {relative}" for relative in result.uncovered]
    if result.qt_mismatch:
        lines.append(result.qt_mismatch)
    lines += [f"Qt-Anbindung fehlt: {name}" for name in result.missing_platforms]
    # Workflow commands need %, CR and LF escaped.
    text = "\n".join(lines).replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
    print(f"::error title=Bestandsliste::{text}", file=sys.stdout)


def current_system() -> str:
    return {"win32": "windows", "darwin": "macos"}.get(sys.platform, "linux")


def run_check(folder: Path, project: Path, out: TextIO, err: TextIO, system: str | None = None) -> int:
    """``bestand_pruefen``: exit code 0 if everything is covered, 1 otherwise (contracts/inventory.md).

    ``system`` is the one the folder was built for, by default the running one. For macOS
    the folder is the app itself (Spec 042).
    """
    system = system or current_system()
    path = project / INVENTORY
    inventory = load(path)
    problems = missing_texts(inventory, path.parent)
    text_version = qt_notices.header_version((path.parent / "qt-third-party.txt").read_text(encoding="utf-8"))
    if text_version != inventory.qt_version:
        problems.append(f"qt-third-party.txt nennt Qt {text_version}, die Liste {inventory.qt_version}")
    if not folder.is_dir():
        raise ValueError(f"Ordner nicht gefunden: {folder}")
    result = check_folder(folder, inventory, system)
    for pattern in result.unused_patterns:
        print(f"Hinweis: Muster ohne Treffer: {pattern}", file=out)
    for problem in problems:
        print(f"Bestandsliste: {problem}", file=err)
    if result.uncovered:
        print(f"Bestandsliste: {len(result.uncovered)} Bibliotheken ohne Eintrag:", file=err)
        for relative in result.uncovered:
            print(f"  {relative}", file=err)
        print(f"Ergänzen in {INVENTORY.as_posix()} (Eintrag mit Lizenztext).", file=err)
    if result.qt_mismatch:
        print(result.qt_mismatch, file=err)
    for name in result.missing_platforms:
        print(f"Qt-Anbindung fehlt im Paket: {name} ({PLATFORM_PLUGINS[system][name]}).", file=err)
    if problems or not result.ok:
        _annotate(problems, result)
        return 1
    print(f"Bestandsliste: {result.files} Bibliotheken geprüft, alle abgedeckt ({len(inventory.for_system(system).entries)} Einträge).",
          file=out)
    return 0
