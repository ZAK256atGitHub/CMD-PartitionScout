"""File names and text of a GitHub release, German and English (Spec 038 R10, Spec 039 R9).

The supported systems and architectures with their minimum versions live here, so that the
build, the release notes and the tests use the same names.
"""

from __future__ import annotations

import platform
import sys
import sysconfig
from dataclasses import dataclass

REPOSITORY_URL = "https://github.com/ZAK256atGitHub/CMD-PartitionScout"
APP_FILE_PREFIX = "CMD-PartitionScout"
# Until somebody has confirmed the packages on a real Mac (docs/OFFENE_PUNKTE.md); also in the READMEs.
UNTESTED_DE = ("Die macOS-Pakete sind automatisch geprüft, aber noch nicht von Hand auf einem Mac getestet. "
               f"Rückmeldungen bitte als [Issue]({REPOSITORY_URL}/issues).")
UNTESTED_EN = ("The macOS packages are checked automatically, but have not been tested by hand on a Mac yet. "
               f"Please report your experience as an [issue]({REPOSITORY_URL}/issues).")


LINUX = "linux"
WINDOWS = "windows"
MACOS = "macos"


@dataclass(frozen=True)
class Target:
    """A system and architecture the release has packages for (Spec 040 data-model.md Target)."""

    system: str             # LINUX, WINDOWS or MACOS
    arch: str               # as in the file names and in the matrix of release.yml
    formats: tuple[str, ...]
    min_system_de: str
    min_system_en: str


LINUX_FORMATS = ("AppImage", "tar.gz")
WINDOWS_FORMATS = ("ZIP",)
MACOS_FORMATS = ("DMG",)

TARGETS: tuple[Target, ...] = (
    Target(
        LINUX, "x86_64", LINUX_FORMATS,
        "Linux x86_64 mit glibc 2.35 oder neuer (z. B. Ubuntu 22.04, Debian 12, Fedora 36 und neuer)",
        "Linux x86_64 with glibc 2.35 or newer (e.g. Ubuntu 22.04, Debian 12, Fedora 36 and later)",
    ),
    # Qt for Python's aarch64 wheels are manylinux_2_39 (Spec 039 research R1).
    Target(
        LINUX, "aarch64", LINUX_FORMATS,
        "Linux aarch64 (ARM, 64 Bit) mit glibc 2.39 oder neuer (z. B. Ubuntu 24.04, Debian 13, "
        "Raspberry Pi OS auf Basis von Debian 13, Fedora 40 und neuer)",
        "Linux aarch64 (ARM, 64-bit) with glibc 2.39 or newer (e.g. Ubuntu 24.04, Debian 13, "
        "Raspberry Pi OS based on Debian 13, Fedora 40 and later)",
    ),
    # Qt 6.12 is the last version for Windows 10 (Spec 040 research R2).
    Target(
        WINDOWS, "x64", WINDOWS_FORMATS,
        "Windows x64: Windows 10 Version 1809 oder neuer, Windows 11",
        "Windows x64: Windows 10 version 1809 or later, Windows 11",
    ),
    Target(
        WINDOWS, "arm64", WINDOWS_FORMATS,
        "Windows ARM64: Windows 11",
        "Windows ARM64: Windows 11",
    ),
    # The Qt libraries are built for macOS 14.4 (Spec 042 research R2).
    Target(
        MACOS, "x64", MACOS_FORMATS,
        "macOS x64 (Mac mit Intel-Prozessor): macOS 14.4 oder neuer",
        "macOS x64 (Mac with Intel processor): macOS 14.4 or later",
    ),
    Target(
        MACOS, "arm64", MACOS_FORMATS,
        "macOS arm64 (Mac mit Apple Silicon, M1 oder neuer): macOS 14.4 oder neuer",
        "macOS arm64 (Mac with Apple silicon, M1 or later): macOS 14.4 or later",
    ),
)


def targets(system: str) -> tuple[Target, ...]:
    return tuple(target for target in TARGETS if target.system == system)


def find_target(system: str, arch: str) -> Target:
    """The target for a system and architecture; ValueError for any other."""
    for target in TARGETS:
        if (target.system, target.arch) == (system, arch):
            return target
    known = ", ".join(f"{target.system}/{target.arch}" for target in TARGETS)
    raise ValueError(f"System und Architektur „{system}/{arch}“ werden nicht unterstützt (nur {known}).")


def current_target() -> Target:
    """The target of the running Python (research R10); ValueError if there are no packages for it."""
    if sys.platform == "win32":
        # Not platform.machine(): under emulation that can name the computer instead of Python.
        name = sysconfig.get_platform()
        return find_target(WINDOWS, {"win-amd64": "x64", "win-arm64": "arm64"}.get(name, name))
    if sys.platform == "darwin":
        machine = platform.machine()
        return find_target(MACOS, {"x86_64": "x64"}.get(machine, machine))
    return find_target(LINUX if sys.platform.startswith("linux") else sys.platform, platform.machine())


def _base_name(version: str, probe: bool) -> str:
    return f"{APP_FILE_PREFIX}-{version}{'-probe' if probe else ''}"


def appimage_name(version: str, machine: str, probe: bool = False) -> str:
    """File name of the AppImage; a probe build carries ``-probe`` (data-model.md Package)."""
    return archive_folder_name(version, machine, probe) + ".AppImage"


def archive_folder_name(version: str, machine: str, probe: bool = False) -> str:
    """Name of the single top folder of the tar.gz (Spec 039 contracts/archive.md)."""
    return f"{_base_name(version, probe)}-{find_target(LINUX, machine).arch}"


def archive_name(version: str, machine: str, probe: bool = False) -> str:
    """File name of the tar.gz (data-model.md Package)."""
    return archive_folder_name(version, machine, probe) + ".tar.gz"


def zip_name(version: str, arch: str, probe: bool = False) -> str:
    """File name of the Windows ZIP; without ``.zip`` also the name of its top folder."""
    return f"{_base_name(version, probe)}-windows-{find_target(WINDOWS, arch).arch}.zip"


def dmg_name(version: str, arch: str, probe: bool = False) -> str:
    """File name of the macOS DMG (Spec 042 data-model.md Package)."""
    return f"{_base_name(version, probe)}-macos-{find_target(MACOS, arch).arch}.dmg"


def _table(version: str, header: tuple[str, str, str]) -> str:
    rows = [f"| {header[0]} | {header[1]} | {header[2]} |", "|---|---|---|"]
    for target in TARGETS:
        if target.system == WINDOWS:
            rows.append(f"| `{zip_name(version, target.arch)}` | Windows {target.arch} | ZIP |")
        elif target.system == MACOS:
            processor = {"x64": "Intel", "arm64": "Apple Silicon"}[target.arch]
            rows.append(f"| `{dmg_name(version, target.arch)}` | macOS {target.arch} ({processor}) | DMG |")
        else:
            rows.append(f"| `{appimage_name(version, target.arch)}` | Linux {target.arch} | AppImage |")
            rows.append(f"| `{archive_name(version, target.arch)}` | Linux {target.arch} | tar.gz |")
    return "\n".join(rows)


def release_notes(version: str) -> str:
    # Placeholder names for the instructions; the table lists the real file names.
    folder = f"{APP_FILE_PREFIX}-{version}-<arch>"
    appimage = f"{folder}.AppImage"
    archive = f"{folder}.tar.gz"
    systems_de = "\n".join(f"- {target.min_system_de}" for target in TARGETS)
    systems_en = "\n".join(f"- {target.min_system_en}" for target in TARGETS)
    return f"""## CMD PartitionScout {version}

**Deutsch** – Pakete für Windows, macOS und Linux, ohne Installation von Python oder Qt.

{_table(version, ("Datei", "System", "Format"))}

### Windows

Welche Datei passt, zeigt „Einstellungen“ → „System“ → „Info“ → „Systemtyp“ (x64 oder ARM).
Die ZIP-Datei zuerst ganz entpacken (Rechtsklick → „Alle extrahieren“), dann im Ordner `cmd-partitionscout.exe` starten.

Das Programm ist nicht digital signiert. Deshalb kann Windows beim ersten Start warnen: „Der Computer wurde durch
Windows geschützt“. Mit „Weitere Informationen“ → „Trotzdem ausführen“ startet es. Vorher lässt sich die Datei prüfen:
`certutil -hashfile <Datei>.zip SHA256` muss die Prüfsumme aus `SHA256SUMS` anzeigen.

### macOS

Welche Datei passt, zeigt Apple-Menü → „Über diesen Mac“: Steht dort „Chip“ (Apple M…), ist es `macos-arm64`,
bei „Prozessor“ (Intel) `macos-x64`. Die DMG-Datei öffnen und „CMD PartitionScout“ auf „Applications“ ziehen.

Die App ist nicht von Apple beglaubigt. Deshalb blockiert macOS den ersten Start. Danach unter „Systemeinstellungen“ →
„Datenschutz & Sicherheit“ ganz unten auf „Dennoch öffnen“ klicken und bestätigen; das ist nur einmal nötig. Der
Eintrag erscheint erst nach dem ersten Startversuch und bleibt etwa eine Stunde. Vorher lässt sich die Datei prüfen:
`shasum -a 256 <Datei>.dmg` muss die Prüfsumme aus `SHA256SUMS` anzeigen.

{UNTESTED_DE}

### Linux

Die Architektur zeigt `uname -m` (`x86_64` oder `aarch64`); `<arch>` unten durch sie ersetzen.

AppImage: `chmod +x {appimage}`, dann `./{appimage}`.
Ohne FUSE startet es mit `./{appimage} --appimage-extract-and-run`.

tar.gz: `tar -xzf {archive}`, dann `./{folder}/cmd-partitionscout`.
Ins Startmenü: `./{folder}/install-menu-entry.sh` (wieder entfernen mit `--remove`).

Prüfsummen: `sha256sum -c SHA256SUMS --ignore-missing`.

### Voraussetzung

{systems_de}

Mehr in der [README]({REPOSITORY_URL}/blob/master/README.de.md).

---

**English** – Packages for Windows, macOS and Linux, no Python or Qt installation needed.

{_table(version, ("File", "System", "Format"))}

### Windows

"Settings" → "System" → "About" → "System type" shows which file fits (x64 or ARM).
First extract the whole ZIP file (right-click → "Extract All"), then run `cmd-partitionscout.exe` in the folder.

The program is not digitally signed, so Windows may warn on the first start: "Windows protected your PC".
Choose "More info" → "Run anyway" to start it. Before that you can check the file:
`certutil -hashfile <file>.zip SHA256` must show the checksum from `SHA256SUMS`.

### macOS

Apple menu → "About This Mac" shows which file fits: "Chip" (Apple M…) means `macos-arm64`, "Processor" (Intel)
means `macos-x64`. Open the DMG file and drag "CMD PartitionScout" onto "Applications".

The app is not notarized by Apple, so macOS blocks the first start. Then go to "System Settings" →
"Privacy & Security", scroll down, click "Open Anyway" and confirm; this is needed only once. The entry appears only
after the first attempt to start the app and stays for about an hour. Before that you can check the file:
`shasum -a 256 <file>.dmg` must show the checksum from `SHA256SUMS`.

{UNTESTED_EN}

### Linux

`uname -m` shows the architecture (`x86_64` or `aarch64`); replace `<arch>` below with it.

AppImage: `chmod +x {appimage}`, then `./{appimage}`.
Without FUSE, run `./{appimage} --appimage-extract-and-run`.

tar.gz: `tar -xzf {archive}`, then `./{folder}/cmd-partitionscout`.
Menu entry: `./{folder}/install-menu-entry.sh` (remove it with `--remove`).

Checksums: `sha256sum -c SHA256SUMS --ignore-missing`.

### Requires

{systems_en}

More in the [README]({REPOSITORY_URL}#readme).
"""
