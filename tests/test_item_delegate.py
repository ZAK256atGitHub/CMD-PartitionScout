"""Shared item delegate: dark theme colours and Windows 11 column widths (Spec 040, T033)."""

from __future__ import annotations

import pytest
from PySide6.QtGui import QBrush, QColor, QPalette
from PySide6.QtWidgets import QApplication, QStyleOptionViewItem, QTableWidget, QTableWidgetItem

from cmd_partitionscout import item_delegate
from cmd_partitionscout.item_delegate import DARK_VARIANTS, ERROR_COLOR, ItemDelegate


@pytest.fixture
def table():
    app = QApplication.instance() or QApplication([])
    widget = QTableWidget(1, 1)
    widget.setItemDelegate(ItemDelegate(widget))
    widget.setItem(0, 0, QTableWidgetItem("32640"))
    yield widget
    widget.deleteLater()
    app.processEvents()


def _text_color(table: QTableWidget, base: str) -> QColor:
    option = QStyleOptionViewItem()
    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Base, QColor(base))
    palette.setColor(QPalette.ColorRole.Text, QColor("#123456"))
    option.palette = palette
    table.itemDelegate().initStyleOption(option, table.model().index(0, 0))
    return option.palette.color(QPalette.ColorRole.Text)


def _contrast(first: QColor, second: QColor) -> float:
    def luminance(color: QColor) -> float:
        parts = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
                 for c in (color.redF(), color.greenF(), color.blueF())]
        return 0.2126 * parts[0] + 0.7152 * parts[1] + 0.0722 * parts[2]

    high, low = sorted((luminance(first), luminance(second)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def test_colours_follow_the_theme(table) -> None:
    table.item(0, 0).setForeground(QBrush(ERROR_COLOR))
    assert _text_color(table, "#ffffff") == ERROR_COLOR
    assert _text_color(table, "#2d2d2d") == DARK_VARIANTS[ERROR_COLOR.name()]


def test_items_without_a_known_colour_stay_unchanged(table) -> None:
    assert _text_color(table, "#2d2d2d") == QColor("#123456")
    table.item(0, 0).setForeground(QBrush(QColor("#00ff00")))
    assert _text_color(table, "#2d2d2d") == QColor("#00ff00")


@pytest.mark.parametrize("light", DARK_VARIANTS)
def test_dark_variants_are_readable(light: str) -> None:
    for background in ("#2d2d2d", "#383838"):   # base and alternate row, Windows 11
        assert _contrast(DARK_VARIANTS[light], QColor(background)) >= 4.5


def test_columns_are_wider_in_the_windows_11_style(table, monkeypatch) -> None:
    monkeypatch.setattr(item_delegate, "extra_cell_width", lambda: 0)
    plain = table.sizeHintForColumn(0)
    monkeypatch.setattr(item_delegate, "extra_cell_width", lambda: 16)
    assert table.sizeHintForColumn(0) == plain + 16
