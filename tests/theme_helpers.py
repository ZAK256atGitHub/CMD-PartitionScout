"""Dark and light application palettes for tests (Spec 041)."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication

DARK_HIGHLIGHT = "#d040d0"


def dark_palette(base: QPalette) -> QPalette:
    """Dark system palette with a highlight colour that no other part uses."""
    palette = QPalette(base)
    role = QPalette.ColorRole
    for background in (role.Window, role.Base, role.Button):
        palette.setColor(background, QColor("#202020"))
    for foreground in (role.WindowText, role.Text, role.ButtonText):
        palette.setColor(foreground, QColor("#f0f0f0"))
    palette.setColor(role.Highlight, QColor(DARK_HIGHLIGHT))
    return palette


def has_text_color(drawn: set[str], color: str) -> bool:
    """Whether text in ``color`` is among the drawn colours.

    Smoothed thin letters rarely reach the exact value, so near ones count.
    """
    wanted = QColor(color)
    return any(
        max(abs(found.red() - wanted.red()), abs(found.green() - wanted.green()),
            abs(found.blue() - wanted.blue())) <= 60
        for found in map(QColor, drawn)
    )


@contextmanager
def dark_theme() -> Iterator[None]:
    """The running application switches to a dark theme and back again."""
    app = QApplication.instance() or QApplication([])
    original = QApplication.palette()
    QApplication.setPalette(dark_palette(original))
    app.processEvents()
    try:
        yield
    finally:
        QApplication.setPalette(original)
        app.processEvents()
