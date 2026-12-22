"""Item delegate shared by the tables and trees: readable colours in a dark
system theme and columns wide enough for the Windows 11 style (Spec 040, T033)."""

from __future__ import annotations

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QBrush, QColor, QPalette
from PySide6.QtWidgets import QApplication, QStyledItemDelegate

# The items carry the colours for a light background; on a dark one these
# variants are drawn instead.
ERROR_COLOR = QColor("#b00000")
HINT_COLOR = QColor("#c05800")
LINK_COLOR = QColor("#1a5fb4")
MUTED_COLOR = QColor("#808080")
DARK_VARIANTS = {
    ERROR_COLOR.name(): QColor("#ff8a80"),
    HINT_COLOR.name(): QColor("#ffb060"),
    LINK_COLOR.name(): QColor("#8ab4f8"),
    MUTED_COLOR.name(): QColor("#a8a8a8"),
}

# The Windows 11 style draws cell text with wider margins than its size hint
# accounts for (about 10 pixels too few), so fitted columns cut off the text.
WINDOWS11_EXTRA_WIDTH = 16


def is_dark(palette: QPalette) -> bool:
    return palette.color(QPalette.ColorRole.Base).lightness() < 128


def extra_cell_width() -> int:
    return WINDOWS11_EXTRA_WIDTH if QApplication.style().name().lower() == "windows11" else 0


class ItemDelegate(QStyledItemDelegate):
    def initStyleOption(self, option, index) -> None:
        super().initStyleOption(option, index)
        brush = index.data(Qt.ItemDataRole.ForegroundRole)
        if brush is None or not is_dark(option.palette):
            return
        variant = DARK_VARIANTS.get(QBrush(brush).color().name())
        if variant is not None:
            palette = QPalette(option.palette)
            palette.setColor(QPalette.ColorRole.Text, variant)
            option.palette = palette

    def sizeHint(self, option, index) -> QSize:
        size = super().sizeHint(option, index)
        return QSize(size.width() + extra_cell_width(), size.height())
