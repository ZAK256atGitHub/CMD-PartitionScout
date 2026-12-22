"""Generate the PNG files and the Windows icon of the app from its SVG files (Spec 036, Spec 040 R6).

Call from the project folder::

    python -m tools.app_icon

Writes src/cmd_partitionscout/icons/app-icon-<n>.png for every size in
ICON_SIZES. The source of each size is its own pixel version app-icon-<n>.svg
if there is one (16, 22 and 24 px), otherwise the large app-icon.svg. The same
images in the sizes ICO_SIZES go into packaging/windows/app-icon.ico, the icon
of the Windows program.
tests/test_app_icon.py compares the checked-in files with a fresh rendering,
so run this after every change to an SVG.
"""

from __future__ import annotations

import os
import struct
import sys
from pathlib import Path

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QRectF, Qt
from PySide6.QtGui import QGuiApplication, QImage, QImageWriter, QPainter
from PySide6.QtSvg import QSvgRenderer

from cmd_partitionscout.app_icon import ICON_SIZES, png_name

PROJECT_DIR = Path(__file__).resolve().parent.parent
ICON_DIR = PROJECT_DIR / "src" / "cmd_partitionscout" / "icons"
SVG_PATH = ICON_DIR / "app-icon.svg"
ICO_PATH = PROJECT_DIR / "packaging" / "windows" / "app-icon.ico"
ICO_SIZES = (16, 20, 24, 32, 40, 48, 64, 256)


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
        raise OSError("Fehler beim Erzeugen eines PNG für das Windows-Symbol")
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


def main() -> int:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    app = QGuiApplication.instance() or QGuiApplication(sys.argv[:1])
    try:
        for target in write_pngs(ICON_DIR):
            print(f"geschrieben: {target.relative_to(PROJECT_DIR)}")
        ICO_PATH.parent.mkdir(parents=True, exist_ok=True)
        ICO_PATH.write_bytes(ico_bytes())
        print(f"geschrieben: {ICO_PATH.relative_to(PROJECT_DIR)}")
    except OSError as error:
        print(error, file=sys.stderr)
        return 1
    finally:
        del app
    return 0


if __name__ == "__main__":
    sys.exit(main())
