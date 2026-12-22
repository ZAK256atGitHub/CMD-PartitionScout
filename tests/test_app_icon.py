"""The app icon: files, colours, up to date with the SVG files, window icon (Spec 036)."""

from __future__ import annotations

import os
import re
import struct
import tomllib
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtCore import QSize
from PySide6.QtGui import QGuiApplication, QImage
from PySide6.QtWidgets import QApplication

from cmd_partitionscout import app as app_module
from cmd_partitionscout import app_icon
from cmd_partitionscout.app_icon import DESKTOP_FILE_NAME, ICON_SIZES, png_name
from tools.app_icon import ICO_PATH, ICO_SIZES, ICON_DIR, SVG_PATH, ico_bytes, render, source_svg, write_pngs

PROJECT_DIR = Path(__file__).resolve().parent.parent
# Colodore colours of the icon: blue, yellow, brown, three greys, white.
COLOURS = {"#2E2C9B", "#EDF171", "#553800", "#4A4A4A", "#7B7B7B", "#B2B2B2", "#FFFFFF"}
PIXEL_SIZES = (16, 22, 24)


@pytest.fixture
def qapp() -> QApplication:
    return QApplication.instance() or QApplication([])


# --- User Story 3: files are complete, valid and generated from the SVG ---

def _colours(path: Path) -> set[str]:
    return {c.upper() for c in re.findall(r"#[0-9A-Fa-f]{6}", path.read_text(encoding="utf-8"))}


@pytest.mark.parametrize("name", ["app-icon.svg"] + [f"app-icon-{n}.svg" for n in PIXEL_SIZES])
def test_svg_uses_only_the_colodore_colours_of_the_icon(name: str) -> None:
    colours = _colours(ICON_DIR / name)
    assert colours and colours <= COLOURS, f"{name}: fremde Farben {sorted(colours - COLOURS)}"


def test_large_svg_uses_every_icon_colour() -> None:
    assert _colours(SVG_PATH) == COLOURS


@pytest.mark.parametrize("size", ICON_SIZES)
def test_each_size_is_rendered_from_its_pixel_version_or_the_large_svg(size: int) -> None:
    expected = ICON_DIR / f"app-icon-{size}.svg" if size in PIXEL_SIZES else SVG_PATH
    assert source_svg(size) == expected


@pytest.mark.parametrize("size", PIXEL_SIZES)
def test_pixel_version_fills_whole_pixels_only(size: int, qapp: QApplication) -> None:
    text = (ICON_DIR / f"app-icon-{size}.svg").read_text(encoding="utf-8")
    assert f'viewBox="0 0 {size} {size}"' in text
    image = render(ICON_DIR / f"app-icon-{size}.svg", size)
    alphas = {image.pixelColor(x, y).alpha() for x in range(size) for y in range(size)}
    assert alphas <= {0, 255}, f"app-icon-{size}.svg hat halbtransparente Kantenpixel"


@pytest.mark.parametrize("size", ICON_SIZES)
def test_png_exists_is_square_and_has_alpha(size: int, qapp: QApplication) -> None:
    path = ICON_DIR / png_name(size)
    assert path.is_file(), f"{path.name} fehlt – python -m tools.app_icon ausführen"
    image = QImage(str(path))
    assert (image.width(), image.height()) == (size, size), f"{path.name} hat falsche Maße"
    assert image.hasAlphaChannel(), f"{path.name} ohne Transparenz"


def _difference(first: QImage, second: QImage) -> tuple[float, float]:
    """Mean channel difference and share of pixels with a channel off by more than 32."""
    a = bytes(first.convertToFormat(QImage.Format.Format_ARGB32).constBits())
    b = bytes(second.convertToFormat(QImage.Format.Format_ARGB32).constBits())
    diffs = [abs(x - y) for x, y in zip(a, b, strict=True)]
    pixels = len(diffs) // 4
    strong = sum(1 for i in range(0, len(diffs), 4) if max(diffs[i:i + 4]) > 32)
    return sum(diffs) / len(diffs), strong / pixels


@pytest.mark.parametrize("size", ICON_SIZES)
def test_png_matches_a_fresh_rendering_of_the_svg(size: int, qapp: QApplication) -> None:
    source = source_svg(size)
    mean, strong = _difference(QImage(str(ICON_DIR / png_name(size))), render(source, size))
    # Pixel versions have no anti-aliased edges: every pixel must match exactly.
    # The large SVG tolerates small rounding differences between Qt versions (research R2).
    ok = mean == 0.0 if size in PIXEL_SIZES else mean < 1.0 and strong <= 0.02
    assert ok, (
        f"{png_name(size)} passt nicht zu {source.name} (mittlere Abweichung {mean:.2f}, "
        f"{strong:.1%} stark abweichende Pixel) – python -m tools.app_icon ausführen")


def test_write_pngs_writes_every_size(tmp_path, qapp: QApplication) -> None:
    written = write_pngs(tmp_path)
    assert [p.name for p in written] == [png_name(n) for n in ICON_SIZES]
    for size, path in zip(ICON_SIZES, written, strict=True):
        assert QImage(str(path)).size() == QSize(size, size)


def _ico_images(data: bytes) -> dict[int, QImage]:
    """The images of an ICO file by edge length, checked against its directory."""
    reserved, kind, count = struct.unpack_from("<HHH", data)
    assert (reserved, kind) == (0, 1)
    images = {}
    end = 6 + 16 * count
    for index in range(count):
        width, height, _, _, planes, bits, size, offset = struct.unpack_from("<BBBBHHII", data, 6 + 16 * index)
        assert width == height and (planes, bits) == (1, 32)
        assert offset == end, "Bilder liegen nicht lückenlos hintereinander"
        end = offset + size
        image = QImage.fromData(data[offset:end], "PNG")
        assert image.width() == image.height() == (width or 256) and image.hasAlphaChannel()
        images[image.width()] = image
    assert end == len(data)
    return images


def test_windows_icon_has_every_size_and_matches_the_svg(qapp: QApplication) -> None:
    """Spec 040 R6: packaging/windows/app-icon.ico, the icon of the Windows program."""
    images = _ico_images(ICO_PATH.read_bytes())
    assert tuple(images) == ICO_SIZES == (16, 20, 24, 32, 40, 48, 64, 256)
    assert tuple(_ico_images(ico_bytes())) == ICO_SIZES
    for size, image in images.items():
        mean, strong = _difference(image, render(source_svg(size), size))
        assert mean < 1.0 and strong <= 0.02, f"{size} px passt nicht – python -m tools.app_icon ausführen"


def test_icons_are_package_data() -> None:
    project = tomllib.loads((PROJECT_DIR / "pyproject.toml").read_text(encoding="utf-8"))
    patterns = project["tool"]["setuptools"]["package-data"]["cmd_partitionscout"]
    assert "icons/*.svg" in patterns and "icons/*.png" in patterns


# --- User Story 1: the application carries the icon ---

def test_app_icon_contains_every_size(qapp: QApplication) -> None:
    sizes = {(s.width(), s.height()) for s in app_icon.app_icon().availableSizes()}
    assert sizes == {(n, n) for n in ICON_SIZES}


def test_missing_files_give_an_empty_icon_without_error(monkeypatch, tmp_path, qapp: QApplication) -> None:
    monkeypatch.setattr(app_icon, "icon_dir", lambda: tmp_path)
    assert app_icon.app_icon().isNull()


def test_configure_application_sets_window_icon_and_desktop_name(qapp: QApplication) -> None:
    previous_icon, previous_name = qapp.windowIcon(), QGuiApplication.desktopFileName()
    try:
        app_icon.configure_application(qapp)
        assert not qapp.windowIcon().isNull()
        assert qapp.windowIcon().actualSize(QSize(512, 512)) == QSize(512, 512)
        assert QGuiApplication.desktopFileName() == DESKTOP_FILE_NAME
    finally:
        qapp.setWindowIcon(previous_icon)
        QGuiApplication.setDesktopFileName(previous_name)


def test_desktop_name_is_the_program_name() -> None:
    project = tomllib.loads((PROJECT_DIR / "pyproject.toml").read_text(encoding="utf-8"))
    assert DESKTOP_FILE_NAME in project["project"]["scripts"]


def test_main_configures_the_application(monkeypatch) -> None:
    calls: list[object] = []

    class FakeApp:
        def __init__(self, argv: list[str]) -> None:
            pass

        def exec(self) -> int:
            return 0

    class FakeWindow:
        def show(self) -> None:
            pass

    monkeypatch.setattr(app_module, "QApplication", FakeApp)
    monkeypatch.setattr(app_module, "MainWindow", FakeWindow)
    monkeypatch.setattr(app_module, "configure_application", calls.append)
    assert app_module.main() == 0
    assert len(calls) == 1 and isinstance(calls[0], FakeApp)
