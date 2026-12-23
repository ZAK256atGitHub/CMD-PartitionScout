"""Corrections for the macOS style (Spec 042); the platform is only pretended here."""

from __future__ import annotations

import pytest
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QApplication, QTableWidget, QTableWidgetItem

from cmd_partitionscout import macos_look
from cmd_partitionscout.analysis_log import HINT, INFO
from cmd_partitionscout.analysis_log_view import AnalysisLogView
from cmd_partitionscout.dev_block_view import DevBlockView
from cmd_partitionscout.macos_look import DARK_GRID_COLOR, INFO_ICON_COLOR, LIGHT_GRID_COLOR, GridDelegate
from cmd_partitionscout.partition_table_view import PartitionTableView
from theme_helpers import dark_theme


@pytest.fixture(autouse=True)
def app():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def macos(monkeypatch):
    monkeypatch.setattr(macos_look.sys, "platform", "darwin")


def _grid_colors(table: QTableWidget) -> set[str]:
    """Colours right of and below the first cell."""
    table.setRowCount(2)
    for column in range(table.columnCount()):
        table.setItem(0, column, QTableWidgetItem(""))
    table.resize(400, 200)
    image = table.viewport().grab().toImage()
    return {image.pixelColor(20, table.rowViewportPosition(1) - 1).name(),
            image.pixelColor(table.columnViewportPosition(1) - 1, 5).name()}


@pytest.mark.parametrize("make", [PartitionTableView, DevBlockView])
def test_grid_follows_the_theme_on_macos(macos, make) -> None:
    view = make()       # keeps its table alive
    table = view.drive_table if isinstance(view, DevBlockView) else view
    for _ in range(2):
        with dark_theme():
            assert _grid_colors(table) == {DARK_GRID_COLOR}
        assert _grid_colors(table) == {LIGHT_GRID_COLOR}


def test_table_created_in_a_dark_theme(macos) -> None:
    with dark_theme():
        assert _grid_colors(PartitionTableView()) == {DARK_GRID_COLOR}


def test_info_icon_on_macos_shows_an_i_in_every_size(macos) -> None:
    icon = macos_look.info_icon()
    assert icon is not None
    for size in (16, 32, 64):
        image = icon.pixmap(size, size).toImage()
        edge = image.width()
        assert image.pixelColor(edge // 2, edge * 9 // 16) == QColor("#ffffff")
        assert image.pixelColor(edge * 4 // 16, edge // 2) == QColor(INFO_ICON_COLOR)
        assert image.pixelColor(0, 0).alpha() == 0


def test_only_info_entries_get_the_own_icon(macos) -> None:
    view = AnalysisLogView()
    own = macos_look.info_icon()
    assert own is not None
    wanted = own.pixmap(16, 16).toImage()
    icons = {level: view._item("1", level, "Text", "", None, ()).icon(1).pixmap(16, 16).toImage()
             for level in (INFO, HINT)}
    assert icons[INFO] == wanted and icons[HINT] != wanted


@pytest.mark.parametrize("platform", ["linux", "win32"])
def test_other_systems_keep_their_style(monkeypatch, platform) -> None:
    monkeypatch.setattr(macos_look.sys, "platform", platform)
    assert macos_look.info_icon() is None
    table = PartitionTableView()
    assert table.showGrid() and not isinstance(table.itemDelegate(), GridDelegate)
