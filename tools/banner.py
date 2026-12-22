"""Draw the README banners and the GitHub social preview (Spec 037).

Call from the project folder::

    python -m tools.banner

Writes docs/images/banner-en.png, banner-de.png (1280x320) and
social-preview.png (1280x640) in the "modern retro" look chosen on
22.12.2026: a rounded card with a dark gradient and scan lines, the app icon
with a glow behind the lamp, the word mark in the own pixel font
(tools/banner_font.py), the slogan in Noto Sans and a bar in the partition
colours of the drive graphic. Run it again after changing the icon or a
slogan; tests/test_banner.py checks the files and the README.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontDatabase,
    QGuiApplication,
    QImage,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QRadialGradient,
)
from PySide6.QtSvg import QSvgRenderer

from cmd_partitionscout.partition_layout import PARTITION_TYPE_COLORS
from tools.banner_font import cells, text_width

PROJECT_DIR = Path(__file__).resolve().parent.parent
IMAGE_DIR = PROJECT_DIR / "docs" / "images"
ICON_PATH = PROJECT_DIR / "src" / "cmd_partitionscout" / "icons" / "app-icon.svg"

NAME = "CMD PartitionScout"
SLOGAN_EN = "Brings light into the dark."
SLOGAN_DE = "Bringt Licht ins Dunkel."
SLOGAN_FONT = "Noto Sans"

# File name -> (width, height, slogan, layout); "row": icon left, text right;
# "stacked": icon centred on top, text centred below.
BANNERS: dict[str, tuple[int, int, str, str]] = {
    "banner-en.png": (1280, 320, SLOGAN_EN, "row"),
    "banner-de.png": (1280, 320, SLOGAN_DE, "row"),
    "social-preview.png": (1280, 640, SLOGAN_EN, "stacked"),
}

CORNER_RADIUS = 28
GRADIENT = ((0.0, "#05050f"), (0.55, "#14134a"), (1.0, "#2E2C9B"))
GLOW = QColor(237, 241, 113)  # Colodore yellow #EDF171
SCAN_LINE = QColor(0, 0, 0, 45)
NAME_TOP, NAME_BOTTOM = QColor("#FFFFFF"), QColor("#706DEB")
NAME_SHADOW = QColor(0, 0, 0, 170)
SLOGAN_COLOUR = QColor("#D8D8F0")
BAR_SHARES = (3, 9, 5, 4, 7, 3, 6, 5, 8, 4)
BAR_GAP, BAR_HEIGHT = 4, 12
MAX_CELL = 9  # edge length of one pixel of the word mark


def _row_colour(row: int) -> QColor:
    """Colour of glyph row 0-6, linear from NAME_TOP to NAME_BOTTOM."""
    t = min(row, 6) / 6
    return QColor(
        round(NAME_TOP.red() + (NAME_BOTTOM.red() - NAME_TOP.red()) * t),
        round(NAME_TOP.green() + (NAME_BOTTOM.green() - NAME_TOP.green()) * t),
        round(NAME_TOP.blue() + (NAME_BOTTOM.blue() - NAME_TOP.blue()) * t),
    )


def _draw_name(painter: QPainter, x: int, y: int, cell: int) -> None:
    name_cells = cells(NAME)
    offset = cell // 2 + 2
    for column, row in name_cells:
        painter.fillRect(x + column * cell + offset, y + row * cell + offset, cell, cell, NAME_SHADOW)
    for column, row in name_cells:
        painter.fillRect(x + column * cell, y + row * cell, cell, cell, _row_colour(row))


def _draw_bar(painter: QPainter, x: int, y: int, width: int) -> None:
    colours = list(PARTITION_TYPE_COLORS.values())
    unit = (width - (len(BAR_SHARES) - 1) * BAR_GAP) / sum(BAR_SHARES)
    left = float(x)
    for index, share in enumerate(BAR_SHARES):
        segment = round(share * unit)
        painter.fillRect(round(left), y, segment, BAR_HEIGHT, QColor(colours[index % len(colours)]))
        left += segment + BAR_GAP


def render(width: int, height: int, slogan: str, layout: str) -> QImage:
    """One banner as a transparent image; corners outside the card stay empty."""
    image = QImage(width, height, QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    card = QPainterPath()
    card.addRoundedRect(QRectF(0, 0, width, height), CORNER_RADIUS, CORNER_RADIUS)
    painter.setClipPath(card)

    gradient = QLinearGradient(0, 0, width, height)
    for stop, colour in GRADIENT:
        gradient.setColorAt(stop, QColor(colour))
    painter.fillRect(0, 0, width, height, gradient)

    stacked = layout == "stacked"
    icon = 260 if stacked else 220
    icon_x = (width - icon) / 2 if stacked else 60
    icon_y = 60 if stacked else (height - icon) / 2 - 10
    glow = QRadialGradient(QPointF(icon_x + icon * 0.45, icon_y + icon * 0.45), icon * 0.9)
    glow.setColorAt(0, QColor(GLOW.red(), GLOW.green(), GLOW.blue(), 70))
    glow.setColorAt(1, QColor(GLOW.red(), GLOW.green(), GLOW.blue(), 0))
    painter.fillRect(0, 0, width, height, glow)

    painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)
    for y in range(0, height, 4):
        painter.fillRect(0, y, width, 1, SCAN_LINE)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    QSvgRenderer(str(ICON_PATH)).render(painter, QRectF(icon_x, icon_y, icon, icon))

    painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)
    text_left = int(icon_x + icon + 56)
    cell = MAX_CELL if stacked else min(MAX_CELL, (width - text_left - 64) // text_width(NAME))
    name_width = text_width(NAME) * cell
    name_x = (width - name_width) // 2 if stacked else text_left
    name_y = int(icon_y + icon + 40) if stacked else 78
    _draw_name(painter, name_x, name_y, cell)

    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)
    font = QFont(SLOGAN_FONT, 30 if stacked else 26)
    font.setWeight(QFont.Weight.Medium)
    font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1.0)
    painter.setFont(font)
    painter.setPen(SLOGAN_COLOUR)
    slogan_y = name_y + 7 * cell + 34
    if stacked:
        painter.drawText(QRectF(0, slogan_y, width, 70), Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop, slogan)
    else:
        painter.drawText(QRectF(name_x, slogan_y, name_width, 70), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop, slogan)

    painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)
    _draw_bar(painter, name_x, slogan_y + (72 if stacked else 62), name_width)
    painter.end()
    return image


def check_inputs() -> None:
    """Raise ValueError if the slogan font is missing or the name has no glyphs."""
    cells(NAME)
    if SLOGAN_FONT not in QFontDatabase.families():
        raise ValueError(f"Schrift „{SLOGAN_FONT}“ ist nicht installiert – bitte installieren, "
                         "die Bilder werden sonst mit einer Ersatzschrift falsch gezeichnet.")


def main() -> int:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    app = QGuiApplication.instance() or QGuiApplication(sys.argv[:1])
    try:
        check_inputs()
        images = {name: render(w, h, slogan, layout) for name, (w, h, slogan, layout) in BANNERS.items()}
        for name, image in images.items():
            target = IMAGE_DIR / name
            if not image.save(str(target)):
                raise OSError(f"Fehler beim Schreiben: {target}")
            print(f"geschrieben: {target.relative_to(PROJECT_DIR)}")
    except (OSError, ValueError) as error:
        print(error, file=sys.stderr)
        return 1
    finally:
        del app
    return 0


if __name__ == "__main__":
    sys.exit(main())
