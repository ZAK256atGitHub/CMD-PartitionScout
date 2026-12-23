"""Contents of the "Über" dialog, without Qt widgets (Spec 032).

Version and technical details for bug reports (data-model.md SystemInfo)
and the license notices of the shipped software (data-model.md
LicenseNotice). The license texts are package data under ``licenses/``.
In the release package (Spec 038) the notices of the components the package
brings along follow, from ``bundle_licenses/inventory.json``.
"""

from __future__ import annotations

import json
import platform
import sys
from dataclasses import dataclass
from importlib import metadata, resources

APPLICATION_NAME = "CMD PartitionScout"
DISTRIBUTION_NAME = "cmd-partitionscout"
# Public repository, also in pyproject.toml ([project.urls]) and both READMEs.
REPOSITORY_URL = "https://github.com/ZAK256atGitHub/CMD-PartitionScout"
UNKNOWN = "unbekannt"
LICENSE_FOLDER = "licenses"
# Written into the release package by packaging/cmd-partitionscout.spec (Spec 038).
BUNDLE_FOLDER = "bundle_licenses"
BUNDLE_INVENTORY = "inventory.json"


def package_system() -> str:
    """The system whose package entries apply: ``windows``, ``macos`` or ``linux`` (Spec 040, Spec 042)."""
    return {"win32": "windows", "darwin": "macos"}.get(sys.platform, "linux")


def application_version() -> str:
    """Installed version of the application, or "unbekannt" (research R1)."""
    try:
        return metadata.version(DISTRIBUTION_NAME)
    except metadata.PackageNotFoundError:
        return UNKNOWN


def operating_system() -> str:
    """Name and version of the operating system (research R4)."""
    system = platform.system()
    if system == "Darwin":
        return f"macOS {platform.mac_ver()[0]}".strip()
    if system == "Windows":
        return f"Windows {platform.release()} ({platform.version()})"
    return f"{system} {platform.release()}".strip()


def _qt_versions() -> tuple[str, str]:
    """Qt and PySide6 versions; needs no running QApplication."""
    import PySide6
    from PySide6.QtCore import qVersion

    return qVersion(), PySide6.__version__


@dataclass(frozen=True)
class SystemInfo:
    application_version: str
    python_version: str
    qt_version: str
    pyside_version: str
    operating_system: str


def system_info() -> SystemInfo:
    qt_version, pyside_version = _qt_versions()
    return SystemInfo(
        application_version=application_version(),
        python_version=platform.python_version(),
        qt_version=qt_version,
        pyside_version=pyside_version,
        operating_system=operating_system(),
    )


def detail_lines(info: SystemInfo) -> list[str]:
    """Technical details, one "Label: value" per line (Spec 032 FR-003b)."""
    return [
        f"Python: {info.python_version}",
        f"Qt: {info.qt_version}",
        f"PySide6: {info.pyside_version}",
        f"Betriebssystem: {info.operating_system}",
    ]


def copy_text(info: SystemInfo) -> str:
    """Clipboard text: name and version first, then one detail per line."""
    return "\n".join([f"{APPLICATION_NAME} {info.application_version}", *detail_lines(info)])


@dataclass(frozen=True)
class LicenseNotice:
    """One shipped software or bundled license text (data-model.md LicenseNotice)."""

    name: str
    version: str
    license_name: str
    source_url: str
    text_file: str
    text_folder: str = LICENSE_FOLDER


def _pyside_version() -> str:
    """Version of Qt for Python: one number if PySide6 and Shiboken agree."""
    import PySide6
    import shiboken6

    pyside, shiboken = PySide6.__version__, shiboken6.__version__
    return pyside if pyside == shiboken else f"{pyside} / Shiboken {shiboken}"


def _bundle_notices(qt_version: str) -> list[LicenseNotice]:
    """Shown entries of the inventory for this system in the release package, empty from the
    sources (Spec 038 R9, Spec 040 FR-007)."""
    if not getattr(sys, "frozen", False):
        return []
    inventory = resources.files("cmd_partitionscout") / BUNDLE_FOLDER / BUNDLE_INVENTORY
    if not inventory.is_file():
        return []
    data = json.loads(inventory.read_text(encoding="utf-8"))
    values = {"{python}": platform.python_version(), "{qt}": qt_version}
    notices = []
    for entry in data["components"]:
        if not entry["shown"] or package_system() not in entry["systems"]:
            continue
        version = entry["version"]
        for placeholder, value in values.items():
            version = version.replace(placeholder, value)
        notices.append(LicenseNotice(entry["name"], version or "–", entry["license_name"], entry["source_url"],
                                     entry["text_file"], BUNDLE_FOLDER))
    return notices


def license_notices() -> list[LicenseNotice]:
    """License notices in display order: application, Qt for Python, Qt, GPL v3 (research R3),
    then in the release package the components it brings along (Spec 038)."""
    qt_version, _ = _qt_versions()
    return [
        LicenseNotice(APPLICATION_NAME, application_version(), "MIT-Lizenz",
                      REPOSITORY_URL, "MIT.txt"),
        LicenseNotice("Qt for Python (PySide6, Shiboken)", _pyside_version(), "GNU LGPL v3",
                      "https://www.qt.io/qt-for-python", "LGPL-3.0.txt"),
        LicenseNotice("Qt", qt_version, "GNU LGPL v3", "https://www.qt.io", "LGPL-3.0.txt"),
        LicenseNotice("GNU General Public License (Grundlage der LGPL v3)", "3", "GNU GPL v3",
                      "https://www.gnu.org/licenses/gpl-3.0.html", "GPL-3.0.txt"),
        *_bundle_notices(qt_version),
    ]


def license_text(notice: LicenseNotice) -> str:
    """Full license text from the package data under ``licenses/`` or ``bundle_licenses/`` (research R2)."""
    folder = resources.files("cmd_partitionscout") / notice.text_folder
    return (folder / notice.text_file).read_text(encoding="utf-8")
