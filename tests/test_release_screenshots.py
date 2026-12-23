"""Pictures of the application for the release run (Spec 042 T012, data-model.md Screenshot)."""

from __future__ import annotations

import io
import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

pytestmark = pytest.mark.skipif(sys.version_info < (3, 11), reason="tomllib ab Python 3.11")

from PySide6.QtGui import QImage
from PySide6.QtWidgets import QApplication

from tools.release import cli, screenshots
from tools.release.screenshots import ABOUT, ANALYSIS, DEV_BLOCK, LICENSES, SCREENSHOTS, Screenshot

PROJECT_DIR = Path(__file__).resolve().parent.parent
IMAGES = PROJECT_DIR / screenshots.IMAGES


@pytest.fixture
def qapp():
    app = QApplication.instance() or QApplication([])
    icon = app.windowIcon()
    yield app
    app.styleHints().unsetColorScheme()
    app.setWindowIcon(icon)


def test_every_scenario_of_the_specification_is_there() -> None:
    """FR-013 and SC-008."""
    names = [shot.name for shot in SCREENSHOTS]
    assert len(names) == len(set(names)) >= 10 and names == sorted(names)
    shown = {(shot.image, shot.view, shot.dark) for shot in SCREENSHOTS}
    assert {("", "partitions", False), ("alle_typen", "partitions", False), ("alle_typen", "partitions", True),
            ("geloescht", "partitions", False), ("viele_luns", "partitions", False), ("gross", "partitions", False),
            ("viele_luns", DEV_BLOCK, False), ("alle_typen", ANALYSIS, False), ("", ABOUT, False),
            ("", LICENSES, False)} <= shown
    assert any(shot.without for shot in SCREENSHOTS), "ein fehlendes Laufwerk fehlt"
    for shot in SCREENSHOTS:
        assert not shot.image or (IMAGES / f"{shot.image}.dhd.xz").is_file(), shot.name


def test_unpacked_files_have_their_full_size_and_one_can_be_left_out(tmp_path) -> None:
    dhd = screenshots.unpack(Screenshot("x", "luns_grenze", without=".s10"), IMAGES, tmp_path)
    assert dhd.stat().st_size == 4194304
    assert sorted(path.name for path in tmp_path.iterdir()) == ["luns_grenze.dhd", "luns_grenze.s01"]


def test_unpacked_content_is_the_checked_in_one(tmp_path) -> None:
    import lzma

    dhd = screenshots.unpack(Screenshot("x", "klein"), IMAGES, tmp_path)
    assert dhd.read_bytes() == lzma.decompress((IMAGES / "klein.dhd.xz").read_bytes())


def test_unknown_image_is_an_error(tmp_path) -> None:
    with pytest.raises(cli.ReleaseError, match="gibtsnicht"):
        screenshots.unpack(Screenshot("x", "gibtsnicht"), IMAGES, tmp_path)


def test_all_pictures_are_written_and_differ(tmp_path, monkeypatch, qapp) -> None:
    chosen = tuple(shot for shot in SCREENSHOTS if not shot.dark and shot.image != "gross")
    monkeypatch.setattr(screenshots, "SCREENSHOTS", chosen)
    out = io.StringIO()
    paths = screenshots.take_all(PROJECT_DIR, tmp_path / "fotos", out)
    assert [path.stem for path in paths] == [shot.name for shot in chosen]
    assert len({path.read_bytes() for path in paths}) == len(paths)
    for path in paths:
        assert not QImage(str(path)).isNull() and path.name in out.getvalue()
