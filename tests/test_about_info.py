"""Contents of the "Über" dialog without Qt widgets (Spec 032, data-model.md)."""

import hashlib
import platform
from importlib import metadata
from pathlib import Path

import PySide6
import shiboken6
from PySide6.QtCore import qVersion

from cmd_partitionscout import about_info
from cmd_partitionscout.about_info import (
    APPLICATION_NAME,
    UNKNOWN,
    SystemInfo,
    application_version,
    copy_text,
    system_info,
)


# --- User Story 1: version and technical details -----------------------------


def test_application_version_comes_from_the_installed_package() -> None:
    # Spec 032 FR-003 / SC-002: the version is kept only in pyproject.toml.
    assert application_version() == metadata.version("cmd-partitionscout")
    assert application_version() != UNKNOWN


def test_application_version_is_unknown_without_package_metadata(monkeypatch) -> None:
    # Spec 032 edge case: started from the sources without installation.
    def missing(name: str) -> str:
        raise metadata.PackageNotFoundError(name)

    monkeypatch.setattr(about_info.metadata, "version", missing)
    assert application_version() == "unbekannt"


def test_system_info_reads_the_running_versions() -> None:
    info = system_info()
    assert info.application_version == application_version()
    assert info.python_version == platform.python_version()
    assert info.qt_version == qVersion()
    assert info.pyside_version == PySide6.__version__
    assert info.operating_system.startswith(platform.system())
    assert info.operating_system.strip() != platform.system()


def test_copy_text_has_name_and_version_first_then_one_detail_per_line() -> None:
    # Spec 032 FR-003b, data-model.md: format of the clipboard text.
    info = SystemInfo(
        application_version="0.1.0",
        python_version="3.14.4",
        qt_version="6.12.1",
        pyside_version="6.12.1",
        operating_system="Linux 7.0.0-48-generic",
    )
    assert copy_text(info).splitlines() == [
        "CMD PartitionScout 0.1.0",
        "Python: 3.14.4",
        "Qt: 6.12.1",
        "PySide6: 6.12.1",
        "Betriebssystem: Linux 7.0.0-48-generic",
    ]
    assert APPLICATION_NAME == "CMD PartitionScout"


# --- Spec 032 US2: license notices -------------------------------------------

LGPL_SHA256 = "e3a994d82e644b03a792a930f574002658412f62407f5fee083f2555c5f23118"
GPL_SHA256 = "3972dc9744f6499f0f9b2dbf76696f2ae7ad8af9b23dde66d6af86c9dfb36986"
REPO_ROOT = Path(__file__).resolve().parent.parent


def test_license_notices_order_and_fields() -> None:
    notices = about_info.license_notices()
    assert [n.text_file for n in notices] == ["MIT.txt", "LGPL-3.0.txt", "LGPL-3.0.txt", "GPL-3.0.txt"]
    app, pyside, qt, gpl = notices
    assert app.name == "CMD PartitionScout"
    assert app.version == about_info.application_version()
    assert app.license_name == "MIT-Lizenz"
    assert app.source_url == "https://github.com/ZAK256atGitHub/CMD-PartitionScout"
    assert pyside.name == "Qt for Python (PySide6, Shiboken)"
    assert PySide6.__version__ in pyside.version
    assert shiboken6.__version__ in pyside.version
    assert pyside.license_name == "GNU LGPL v3"
    assert pyside.source_url == "https://www.qt.io/qt-for-python"
    assert qt.name == "Qt"
    assert qt.version == qVersion()
    assert qt.license_name == "GNU LGPL v3"
    assert qt.source_url == "https://www.qt.io"
    assert gpl.version == "3"
    assert gpl.license_name == "GNU GPL v3"
    assert gpl.source_url == "https://www.gnu.org/licenses/gpl-3.0.html"
    for notice in notices:
        assert notice.source_url.startswith("https://")


def test_repository_url_is_the_same_everywhere() -> None:
    """pyproject.toml, both READMEs and the publishing tool name the address the dialog links to."""
    from tools.publish import cli

    url = about_info.REPOSITORY_URL
    assert url == cli.REPOSITORY_URL
    pyproject = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert f'Homepage = "{url}"' in pyproject
    assert f'Issues = "{url}/issues"' in pyproject
    for readme in ("README.md", "README.de.md"):
        assert f"git clone {url}.git" in (REPO_ROOT / readme).read_text(encoding="utf-8")


def test_license_text_is_available_for_every_notice() -> None:
    for notice in about_info.license_notices():
        assert about_info.license_text(notice).strip()


def test_mit_text_equals_repository_license() -> None:
    notice = about_info.license_notices()[0]
    assert about_info.license_text(notice).encode("utf-8") == (REPO_ROOT / "LICENSE").read_bytes()


def test_gnu_license_texts_are_unchanged() -> None:
    by_file = {n.text_file: n for n in about_info.license_notices()}
    for file_name, expected in (("LGPL-3.0.txt", LGPL_SHA256), ("GPL-3.0.txt", GPL_SHA256)):
        text = about_info.license_text(by_file[file_name])
        assert hashlib.sha256(text.encode("utf-8")).hexdigest() == expected
