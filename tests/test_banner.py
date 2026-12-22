"""README banners and social preview: files, sizes, README embedding, input checks (Spec 037)."""

from __future__ import annotations

import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QApplication

from tools import banner
from tools.banner import BANNERS, IMAGE_DIR, NAME
from tools.banner_font import ADVANCE, GLYPHS, cells, text_width

PROJECT_DIR = Path(__file__).resolve().parent.parent
EMBEDDING = {
    "README.md": "![CMD PartitionScout – Brings light into the dark.](docs/images/banner-en.png)",
    "README.de.md": "![CMD PartitionScout – Bringt Licht ins Dunkel.](docs/images/banner-de.png)",
}


@pytest.fixture
def qapp() -> QApplication:
    return QApplication.instance() or QApplication([])


# --- User Story 1: each README shows its banner first ---

@pytest.mark.parametrize("readme", sorted(EMBEDDING))
def test_readme_starts_with_its_banner(readme: str) -> None:
    lines = (PROJECT_DIR / readme).read_text(encoding="utf-8").splitlines()
    first = next(line for line in lines if line.strip())
    assert first == EMBEDDING[readme], f"{readme} beginnt nicht mit dem Banner"


@pytest.mark.parametrize("readme", sorted(EMBEDDING))
def test_readme_embeds_an_image_of_the_banner_table(readme: str) -> None:
    target = EMBEDDING[readme].rsplit("(", 1)[1].rstrip(")")
    assert Path(target).name in BANNERS


# --- User Story 2: the social preview fits GitHub's limits ---

def test_social_preview_is_1280_by_640_and_below_one_megabyte(qapp: QApplication) -> None:
    path = IMAGE_DIR / "social-preview.png"
    assert QImage(str(path)).size().toTuple() == (1280, 640)
    assert path.stat().st_size < 1024 * 1024


# --- User Story 3: files are complete and the tool checks its inputs ---

@pytest.mark.parametrize("name", sorted(BANNERS))
def test_image_exists_with_size_and_transparent_corner(name: str, qapp: QApplication) -> None:
    path = IMAGE_DIR / name
    assert path.is_file(), f"{name} fehlt – python -m tools.banner ausführen"
    image = QImage(str(path))
    width, height = BANNERS[name][:2]
    assert (image.width(), image.height()) == (width, height), (
        f"{name} hat falsche Maße – python -m tools.banner ausführen")
    assert image.hasAlphaChannel() and image.pixelColor(0, 0).alpha() == 0, f"{name} ohne durchsichtige Ecke"


def test_pixel_font_covers_the_name() -> None:
    assert set(NAME) <= set(GLYPHS)
    assert all(len(glyph) == 7 and all(len(line) == 5 for line in glyph) for glyph in GLYPHS.values())
    assert text_width(NAME) == len(NAME) * ADVANCE - 1
    assert max(column for column, _ in cells(NAME)) < text_width(NAME)


def test_pixel_font_names_a_missing_character() -> None:
    with pytest.raises(ValueError, match="'Ü'"):
        cells("CMD Ü")


def test_render_gives_the_requested_size(qapp: QApplication) -> None:
    assert banner.render(1280, 320, "x", "row").size().toTuple() == (1280, 320)


def test_missing_font_stops_without_writing(monkeypatch, tmp_path, capsys) -> None:
    monkeypatch.setattr(banner, "SLOGAN_FONT", "Keine Solche Schrift")
    monkeypatch.setattr(banner, "IMAGE_DIR", tmp_path)
    assert banner.main() == 1
    assert list(tmp_path.iterdir()) == []
    assert "Keine Solche Schrift" in capsys.readouterr().err


def test_missing_glyph_stops_without_writing(monkeypatch, tmp_path, capsys) -> None:
    monkeypatch.setattr(banner, "NAME", "CMD Ü")
    monkeypatch.setattr(banner, "IMAGE_DIR", tmp_path)
    assert banner.main() == 1
    assert list(tmp_path.iterdir()) == []
    assert "'Ü'" in capsys.readouterr().err
