"""Generate the PNG files, the Windows and the macOS icon of the app from its SVG files (Spec 036, 040, 042).

Call from the project folder::

    python -m tools.app_icon

Writes src/cmd_partitionscout/icons/app-icon-<n>.png for every size in
ICON_SIZES. The source of each size is its own pixel version app-icon-<n>.svg
if there is one (16, 22 and 24 px), otherwise the large app-icon.svg. The same
images in the sizes ICO_SIZES go into packaging/windows/app-icon.ico, the icon
of the Windows program. packaging/macos/app-icon.icns has the drawing on a dark
rounded tile, because macOS 26 puts free-form icons on a grey one (Spec 042 R8).
tests/test_app_icon.py compares the checked-in files with a fresh rendering,
so run this after every change to an SVG.
"""

from __future__ import annotations

import os
import struct
import sys
from pathlib import Path

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QGuiApplication,
    QImage,
    QImageWriter,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QRadialGradient,
)
from PySide6.QtSvg import QSvgRenderer

from cmd_partitionscout.app_icon import ICON_SIZES, png_name

PROJECT_DIR = Path(__file__).resolve().parent.parent
ICON_DIR = PROJECT_DIR / "src" / "cmd_partitionscout" / "icons"
SVG_PATH = ICON_DIR / "app-icon.svg"
ICO_PATH = PROJECT_DIR / "packaging" / "windows" / "app-icon.ico"
ICO_SIZES = (16, 20, 24, 32, 40, 48, 64, 256)

ICNS_PATH = PROJECT_DIR / "packaging" / "macos" / "app-icon.icns"
# Type code -> edge length. The small ones hold ARGB data like those of iconutil, the
# others PNG; ic11 to ic14 and ic10 are the @2x images of 16, 32, 128, 256 and 512.
ICNS_ARGB_TYPES = {"ic04": 16, "ic05": 32}
ICNS_PNG_TYPES = {"ic11": 32, "ic12": 64, "ic07": 128, "ic13": 256, "ic08": 256, "ic14": 512, "ic09": 512,
                  "ic10": 1024}
# Apple's grid on a canvas of 1024: the tile leaves a margin of 100 on every side.
MAC_CANVAS = 1024
MAC_TILE = 824
MAC_RADIUS = 185.4
# Starts in the corner of the tile, which cuts off the end of the lamp: nothing may stick
# out, or macOS 26 treats the icon as free-form.
MAC_DRAWING = 770
# Like the README banner (tools/banner.py), but darker at the end, so that the disc stands out.
MAC_GRADIENT = ((0.0, "#05050f"), (0.55, "#0e0d33"), (1.0, "#1a1858"))
MAC_GLOW = QColor(237, 241, 113)


def source_svg(size: int, source_dir: Path = ICON_DIR) -> Path:
    """The SVG a size is rendered from: its pixel version, else the large SVG."""
    pixel_version = source_dir / f"app-icon-{size}.svg"
    return pixel_version if pixel_version.is_file() else source_dir / SVG_PATH.name


def render(svg_path: Path, size: int) -> QImage:
    """The SVG as a square, transparent image of the given size."""
    renderer = QSvgRenderer(str(svg_path))
    if not renderer.isValid():
        raise ValueError(f"SVG nicht lesbar: {svg_path}")
    image = QImage(size, size, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    renderer.render(painter, QRectF(0, 0, size, size))
    painter.end()
    return image.convertToFormat(QImage.Format.Format_ARGB32)


def write_pngs(folder: Path, source_dir: Path = ICON_DIR) -> list[Path]:
    """Write every size as app-icon-<n>.png into folder; return the files."""
    written = []
    for size in ICON_SIZES:
        target = folder / png_name(size)
        # The format follows from the suffix .png.
        if not render(source_svg(size, source_dir), size).save(str(target)):
            raise OSError(f"Fehler beim Schreiben: {target}")
        written.append(target)
    return written


def _png(image: QImage) -> bytes:
    data = QByteArray()
    buffer = QBuffer(data)
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    if not QImageWriter(buffer, QByteArray(b"png")).write(image):
        raise OSError("Fehler beim Erzeugen eines PNG für das Programmsymbol")
    return bytes(data.data())


def ico_bytes(source_dir: Path = ICON_DIR) -> bytes:
    """All sizes as PNG images in one ICO container (understood since Windows Vista)."""
    images = [_png(render(source_svg(size, source_dir), size)) for size in ICO_SIZES]
    header = struct.pack("<HHH", 0, 1, len(images))
    offset = len(header) + 16 * len(images)
    directory = b""
    for size, data in zip(ICO_SIZES, images, strict=True):
        edge = size % 256       # 0 stands for 256
        directory += struct.pack("<BBBBHHII", edge, edge, 0, 0, 1, 32, len(data), offset)
        offset += len(data)
    return header + directory + b"".join(images)


def render_mac(size: int, source_dir: Path = ICON_DIR) -> QImage:
    """The large drawing on the dark tile of the macOS icon (Spec 042 R8)."""
    image = QImage(size, size, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.scale(size / MAC_CANVAS, size / MAC_CANVAS)
    margin = (MAC_CANVAS - MAC_TILE) / 2
    tile = QPainterPath()
    tile.addRoundedRect(QRectF(margin, margin, MAC_TILE, MAC_TILE), MAC_RADIUS, MAC_RADIUS)
    gradient = QLinearGradient(margin, margin, margin + MAC_TILE, margin + MAC_TILE)
    for stop, colour in MAC_GRADIENT:
        gradient.setColorAt(stop, QColor(colour))
    painter.fillPath(tile, gradient)
    glow = QRadialGradient(QPointF(margin + MAC_TILE * 0.36, margin + MAC_TILE * 0.36), MAC_TILE * 0.6)
    glow.setColorAt(0, QColor(MAC_GLOW.red(), MAC_GLOW.green(), MAC_GLOW.blue(), 70))
    glow.setColorAt(1, QColor(MAC_GLOW.red(), MAC_GLOW.green(), MAC_GLOW.blue(), 0))
    painter.fillPath(tile, glow)
    painter.setClipPath(tile)
    QSvgRenderer(str(source_dir / SVG_PATH.name)).render(painter, QRectF(margin, margin, MAC_DRAWING, MAC_DRAWING))
    painter.end()
    return image.convertToFormat(QImage.Format.Format_ARGB32)


def _packed(channel: bytes) -> bytes:
    """One colour channel in the run-length format of ICNS, as literal runs only."""
    runs = (channel[start:start + 128] for start in range(0, len(channel), 128))
    return b"".join(bytes([len(run) - 1]) + run for run in runs)


def _argb(image: QImage) -> bytes:
    data = bytes(image.constBits())     # B, G, R, A for every pixel, lines without padding
    return b"ARGB" + b"".join(_packed(data[offset::4]) for offset in (3, 2, 1, 0))


def icns_bytes(source_dir: Path = ICON_DIR) -> bytes:
    """The macOS icon in every size, without iconutil, so that it can be made on Linux."""
    images = {size: render_mac(size, source_dir) for size in sorted({*ICNS_ARGB_TYPES.values(),
                                                                     *ICNS_PNG_TYPES.values()})}
    blocks = [(code, _argb(images[size])) for code, size in ICNS_ARGB_TYPES.items()]
    blocks += [(code, _png(images[size])) for code, size in ICNS_PNG_TYPES.items()]
    body = b"".join(code.encode("ascii") + struct.pack(">I", len(data) + 8) + data for code, data in blocks)
    return b"icns" + struct.pack(">I", len(body) + 8) + body


def main() -> int:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    app = QGuiApplication.instance() or QGuiApplication(sys.argv[:1])
    try:
        for target in write_pngs(ICON_DIR):
            print(f"geschrieben: {target.relative_to(PROJECT_DIR)}")
        ICO_PATH.parent.mkdir(parents=True, exist_ok=True)
        ICO_PATH.write_bytes(ico_bytes())
        print(f"geschrieben: {ICO_PATH.relative_to(PROJECT_DIR)}")
        ICNS_PATH.parent.mkdir(parents=True, exist_ok=True)
        ICNS_PATH.write_bytes(icns_bytes())
        print(f"geschrieben: {ICNS_PATH.relative_to(PROJECT_DIR)}")
    except OSError as error:
        print(error, file=sys.stderr)
        return 1
    finally:
        del app
    return 0


if __name__ == "__main__":
    sys.exit(main())
