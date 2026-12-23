"""Corrections for the macOS style of Qt (Spec 042, found on the first pictures).

Other systems keep what their style draws.
"""

from __future__ import annotations

import sys

from PySide6.QtCore import QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import QTableView

from cmd_partitionscout.item_delegate import ItemDelegate, is_dark

# The macOS style draws the grid in #e0e0e0, also on a dark background.
LIGHT_GRID_COLOR = "#e0e0e0"
DARK_GRID_COLOR = "#505050"
INFO_ICON_COLOR = "#1a6fd4"


class GridDelegate(ItemDelegate):
    """Draws the grid itself, in a colour that fits the current theme.

    A style sheet with ``gridline-color`` can keep the old colour after the
    theme has changed, so the colour is chosen on every paint.
    """

    def paint(self, painter, option, index) -> None:
        super().paint(painter, option, index)
        painter.save()
        painter.setPen(QColor(DARK_GRID_COLOR if is_dark(option.palette) else LIGHT_GRID_COLOR))
        painter.drawLine(option.rect.topRight(), option.rect.bottomRight())
        painter.drawLine(option.rect.bottomLeft(), option.rect.bottomRight())
        painter.restore()

    def sizeHint(self, option, index) -> QSize:
        # The view adds this pixel only for its own grid.
        return super().sizeHint(option, index) + QSize(1, 1)


def soften_grid(table: QTableView) -> None:
    """Replaces grid and delegate of ``table`` on macOS."""
    if sys.platform == "darwin":
        table.setShowGrid(False)
        table.setItemDelegate(GridDelegate(table))


def info_icon() -> QIcon | None:
    """An "i" on a blue disc; ``None`` where the icon of the style is good.

    The macOS style shows a pale speech bubble with an exclamation mark.
    """
    if sys.platform != "darwin":
        return None
    icon = QIcon()
    for size in (16, 32, 64):
        pixmap = QPixmap(size, size)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.scale(size / 16, size / 16)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(INFO_ICON_COLOR))
        painter.drawEllipse(QRectF(1, 1, 14, 14))
        painter.setBrush(QColor("#ffffff"))
        painter.drawEllipse(QPointF(8, 4.8), 1.2, 1.2)
        painter.drawRect(QRectF(7, 7, 2, 5))
        painter.end()
        icon.addPixmap(pixmap)
    return icon
