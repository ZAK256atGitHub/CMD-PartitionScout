"""Contents of the "Über" dialog, without Qt widgets (Spec 032).

Version and technical details for bug reports (data-model.md SystemInfo)
and the license notices of the shipped software (data-model.md
LicenseNotice). The license texts are package data under ``licenses/``.
"""

from __future__ import annotations

import platform
from dataclasses import dataclass
from importlib import metadata, resources

APPLICATION_NAME = "CMD PartitionScout"
DISTRIBUTION_NAME = "cmd-partitionscout"
# Public repository, also in pyproject.toml ([project.urls]) and both READMEs.
REPOSITORY_URL = "https://github.com/ZAK256atGitHub/CMD-PartitionScout"
UNKNOWN = "unbekannt"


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


def _pyside_version() -> str:
    """Version of Qt for Python: one number if PySide6 and Shiboken agree."""
    import PySide6
    import shiboken6

    pyside, shiboken = PySide6.__version__, shiboken6.__version__
    return pyside if pyside == shiboken else f"{pyside} / Shiboken {shiboken}"


def license_notices() -> list[LicenseNotice]:
    """License notices in display order: application, Qt for Python, Qt, GPL v3 (research R3)."""
    qt_version, _ = _qt_versions()
    return [
        LicenseNotice(APPLICATION_NAME, application_version(), "MIT-Lizenz",
                      REPOSITORY_URL, "MIT.txt"),
        LicenseNotice("Qt for Python (PySide6, Shiboken)", _pyside_version(), "GNU LGPL v3",
                      "https://www.qt.io/qt-for-python", "LGPL-3.0.txt"),
        LicenseNotice("Qt", qt_version, "GNU LGPL v3", "https://www.qt.io", "LGPL-3.0.txt"),
        LicenseNotice("GNU General Public License (Grundlage der LGPL v3)", "3", "GNU GPL v3",
                      "https://www.gnu.org/licenses/gpl-3.0.html", "GPL-3.0.txt"),
    ]


def license_text(notice: LicenseNotice) -> str:
    """Full license text from the package data under ``licenses/`` (research R2)."""
    return (resources.files("cmd_partitionscout") / "licenses" / notice.text_file).read_text(encoding="utf-8")
