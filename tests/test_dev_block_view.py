"""Spec 014: the DevBlock tab widget."""

import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtWidgets import QApplication

from cmd_partitionscout.dev_block import parse_dev_block, read_config_block
from cmd_partitionscout.dev_block_view import MISSING_MESSAGE, DevBlockView, hex_dump_text
from cmd_partitionscout.disk_set import build_disk_layouts, find_lun_files, read_drive_map
from lun_fixtures import build_dhd, write_lun

HEADER = {
    0x400: bytes.fromhex("94 6C 00 0E 26 05"),
    0x410: b"    1.9203/22/96",
    0x5E0: bytes.fromhex("00 0A 01 01 0A 80"),
}


@pytest.fixture
def app():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def view_with_set(app, tmp_path: Path):
    dhd = build_dhd(
        tmp_path / "a.dhd", 8,
        drive_map=[(0, 0, 0), (0, 1, 8), (2, 0, 16)], table_end=24, config=HEADER,
    )
    write_lun(dhd, 0, 1, 8 * 512)
    write_lun(dhd, 3, 4, 4 * 512)
    layouts = build_disk_layouts(find_lun_files(dhd), read_drive_map(dhd, 0))
    view = DevBlockView()
    view.set_dev_block(parse_dev_block(read_config_block(dhd, 0)), layouts)
    return view


def top_level_names(view: DevBlockView) -> list[str]:
    tree = view.field_tree
    return [tree.topLevelItem(index).text(0) for index in range(tree.topLevelItemCount())]


def find_item(view: DevBlockView, name: str):
    tree = view.field_tree

    def walk(item):
        if item.text(0) == name:
            return item
        for index in range(item.childCount()):
            found = walk(item.child(index))
            if found is not None:
                return found
        return None

    for index in range(tree.topLevelItemCount()):
        found = walk(tree.topLevelItem(index))
        if found is not None:
            return found
    raise AssertionError(name)


def select_drive_row(view: DevBlockView, row: int) -> None:
    view.drive_table.selectRow(row)


# --- US1: field tree ---------------------------------------------------------

def test_field_tree_has_groups_and_columns(view_with_set) -> None:
    view = view_with_set
    assert view.stack.currentIndex() == 2
    assert top_level_names(view) == ["System-Header", "Laufwerkstabelle", "Geräteparameter", "Signatur"]
    assert [view.field_tree.headerItem().text(column) for column in range(4)] == [
        "Feld", "Offset", "Roh", "Wert",
    ]
    address = find_item(view, "Geräteadresse")
    assert (address.text(1), address.text(2), address.text(3)) == ("$05E1", "0A", "10")
    location = find_item(view, "Lage Partitionstabelle")
    assert location.text(1) == "$05E6–$05E7"


def test_empty_os_entries_are_collapsed(view_with_set) -> None:
    view = view_with_set
    os0 = find_item(view, "OS 0 – HD-DOS")
    os2 = find_item(view, "OS 2 (leer)")
    assert os0.isExpanded() and not os2.isExpanded()
    assert find_item(view, "OS 1 – GEOS-OS (leer)") is not None
    version = next(os0.child(i) for i in range(os0.childCount()) if os0.child(i).text(0) == "Version")
    assert version.text(3) == "1.92"


def test_long_raw_values_are_shortened(view_with_set) -> None:
    unknown = find_item(view_with_set, "OS 0 – HD-DOS").child(7)
    assert unknown.text(0) == "unbekannt"
    assert unknown.text(2).endswith("…")
    assert unknown.font(0).italic()


def test_show_missing_and_clear(app) -> None:
    view = DevBlockView()
    view.show_missing()
    assert view.stack.currentIndex() == 1
    assert view.message_label.text() == MISSING_MESSAGE
    view.clear()
    assert view.stack.currentIndex() == 0
    assert view.field_tree.topLevelItemCount() == 0
    assert view.drive_table.rowCount() == 0
    assert view.hex_view.toPlainText() == ""


# --- US2: drive list ---------------------------------------------------------

def test_drive_table_has_all_slots_and_extra_rows(view_with_set) -> None:
    table = view_with_set.drive_table
    assert table.columnCount() == 12
    assert table.rowCount() == 57
    first = [table.item(0, column).text() for column in range(12)]
    assert first == ["0", "$0500", "$00", "0", "0", "0", "8", "8", "4 KB", "a.dhd", "4 KB", "ok"]
    assert table.item(2, 11).text() == "Datei fehlt"
    assert table.item(2, 10).text() == "fehlt"
    assert table.item(2, 11).foreground().color().name() == "#b00000"
    assert table.item(3, 11).text() == "Endmarke"
    assert table.item(4, 11).text() == "hinter Endmarke (ignoriert)"
    assert table.item(4, 0).foreground().color().name() == "#808080"
    assert [table.item(56, column).text() for column in (0, 1, 2, 3, 4, 9, 11)] == [
        "–", "–", "–", "3", "4", "a.s34", "nicht in Laufwerkstabelle",
    ]
    assert "fehlt" in table.item(2, 0).toolTip()


def test_drive_table_is_read_only(view_with_set) -> None:
    from PySide6.QtWidgets import QAbstractItemView

    table = view_with_set.drive_table
    assert table.editTriggers() == QAbstractItemView.EditTrigger.NoEditTriggers
    assert table.selectionMode() == QAbstractItemView.SelectionMode.SingleSelection
    assert not table.isSortingEnabled()


def test_summary_in_field_tree(view_with_set) -> None:
    assert find_item(view_with_set, "Laufwerke").text(3) == "3"
    assert find_item(view_with_set, "Endmarke").text(3) == "Slot 3"


# --- US3: hex dump -----------------------------------------------------------

def test_hex_dump_format(view_with_set) -> None:
    lines = view_with_set.hex_view.toPlainText().split("\n")
    assert len(lines) == 32
    assert lines[0] == "$0400  94 6C 00 0E 26 05 00 00 00 00 00 00 00 00 00 00  .l..&..........."
    assert lines[31].startswith("$05F0  43 4D 44 20 48 44 20 20")
    assert lines[31].endswith("CMD HD  .......`")
    assert hex_dump_text(bytes(512)).count("\n") == 31


def test_slot_selection_highlights_its_bytes(view_with_set) -> None:
    view = view_with_set
    select_drive_row(view, 1)
    assert view.highlighted_offsets() == (0x501, 0x539, 0x571, 0x5A9)
    assert len(view.hex_view.extraSelections()) == 8
    selection = view.hex_view.extraSelections()[0]
    assert selection.cursor.selectedText() == "01"


def test_field_selection_highlights_and_clears_drive_selection(view_with_set) -> None:
    view = view_with_set
    select_drive_row(view, 1)
    find_item(view, "Geräteadresse").setSelected(True)
    assert view.highlighted_offsets() == (0x5E1,)
    assert view.selected_row() is None
    assert view.hex_view.extraSelections()[0].cursor.selectedText() == "0A"


def test_group_selection_highlights_all_bytes(view_with_set) -> None:
    view = view_with_set
    find_item(view, "Laufwerkstabelle").setSelected(True)
    assert view.highlighted_offsets() == tuple(range(0x500, 0x5E0))
    view.field_tree.clearSelection()
    find_item(view, "Signatur").setSelected(True)
    assert view.highlighted_offsets() == tuple(range(0x5F0, 0x600))


def test_extra_row_and_no_selection_highlight_nothing(view_with_set) -> None:
    view = view_with_set
    select_drive_row(view, 56)
    assert view.highlighted_offsets() == ()
    view.drive_table.clearSelection()
    assert view.highlighted_offsets() == ()


def test_drive_selection_clears_field_selection(view_with_set) -> None:
    view = view_with_set
    find_item(view, "Geräteadresse").setSelected(True)
    select_drive_row(view, 0)
    assert view.field_tree.selectedItems() == []
    assert view.highlighted_offsets() == (0x500, 0x538, 0x570, 0x5A8)


# --- US4: disk_selected ------------------------------------------------------

def test_disk_selected_only_on_user_selection(view_with_set) -> None:
    view = view_with_set
    received = []
    view.disk_selected.connect(received.append)
    select_drive_row(view, 1)
    select_drive_row(view, 3)     # end marker: no disk
    select_drive_row(view, 56)    # extra row
    assert received == [1, None, 3]

    received.clear()
    view.select_disk_index(2)
    assert received == []
    assert view.selected_row().disk_index == 2
    assert view.highlighted_offsets() == (0x502, 0x53A, 0x572, 0x5AA)
    view.select_disk_index(None)
    assert view.selected_row() is None and received == []
    assert view.highlighted_offsets() == ()


def test_field_selection_deselects_disk_with_signal(view_with_set) -> None:
    view = view_with_set
    received = []
    view.disk_selected.connect(received.append)
    select_drive_row(view, 0)
    find_item(view, "Geräteadresse").setSelected(True)
    assert received == [0, None]


def test_set_dev_block_does_not_emit(app, tmp_path: Path) -> None:
    dhd = build_dhd(tmp_path / "a.dhd", 8)
    view = DevBlockView()
    received = []
    view.disk_selected.connect(received.append)
    view.set_dev_block(parse_dev_block(read_config_block(dhd, 0)), ())
    view.clear()
    assert received == []


# --- Spec 017: selection from the analysis log ------------------------------

def test_select_slot_selects_row_highlights_and_emits(view_with_set) -> None:
    view = view_with_set
    received = []
    view.disk_selected.connect(received.append)

    view.select_slot(1)
    assert view.selected_row().slot.slot == 1
    assert view.highlighted_offsets() == (0x501, 0x539, 0x571, 0x5A9)
    assert received == [1]

    view.select_slot(3)   # end marker: no disk
    assert view.selected_row().slot.slot == 3
    assert received == [1, None]

    view.select_slot(99)  # unknown slot: nothing changes
    assert view.selected_row().slot.slot == 3


def test_select_field_selects_first_field_and_clears_drive_selection(view_with_set) -> None:
    view = view_with_set
    received = []
    view.select_slot(1)
    view.disk_selected.connect(received.append)
    find_item(view, "System-Header").child(2).setExpanded(False)

    view.select_field(0x5F0)
    selected = view.field_tree.selectedItems()
    assert len(selected) == 1 and selected[0].text(0) == "Erkennungstext"
    assert view.selected_row() is None
    assert received == [None]
    assert view.highlighted_offsets() == tuple(range(0x5F0, 0x5F8))

    view.select_field(0x490)   # inside the collapsed, empty OS 2 entry
    selected = view.field_tree.selectedItems()[0]
    assert selected.parent().isExpanded()
    assert 0x490 in view.highlighted_offsets()

    view.select_field(0x5E1)
    assert view.field_tree.selectedItems()[0].text(0) == "Geräteadresse"
    assert view.highlighted_offsets() == (0x5E1,)


def test_the_three_areas_can_be_resized(view_with_set, app) -> None:
    """Spec 014 FR-002: field list, drive list and hex dump sit in draggable splitters."""
    view = view_with_set
    view.resize(1000, 600)
    view.show()
    app.processEvents()
    outer = view.splitter
    left = outer.widget(0)
    assert outer.widget(1) is view.hex_view
    assert left.widget(0) is view.field_tree and left.widget(1) is view.drive_table

    hex_before = view.hex_view.width()
    outer.moveSplitter(outer.width() // 3, 1)
    app.processEvents()
    assert view.hex_view.width() > hex_before

    table_before = view.drive_table.height()
    total = view.field_tree.height() + table_before
    left.moveSplitter(left.height() // 4, 1)
    app.processEvents()
    assert view.drive_table.height() > table_before
    assert view.field_tree.height() + view.drive_table.height() == total
    view.close()
