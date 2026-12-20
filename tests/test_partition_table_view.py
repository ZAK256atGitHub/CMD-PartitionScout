from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from cmd_partitionscout.partition_model import PartitionEntry
from cmd_partitionscout.partition_table_view import PartitionTableView


def test_partition_table_has_fixed_readonly_columns_and_original_order() -> None:
    _app = QApplication.instance() or QApplication([])
    table = PartitionTableView()

    partitions = (
        PartitionEntry(
            partition_id=7,
            order=0,
            partition_number=0,
            is_system_partition=True,
            partition_type=0xFF,
            partition_type_name="Systempartition",
            partition_name="SYSTEM",
            start_scsi_blocks=0x200,
            size_scsi_blocks=0x90,
            raw_data=b"\x00" * 32,
        ),
        PartitionEntry(
            partition_id=12,
            order=1,
            partition_number=1,
            is_system_partition=False,
            partition_type=0x01,
            partition_type_name="Native",
            partition_name="DATA",
            start_scsi_blocks=0x290,
            size_scsi_blocks=0x200,
            raw_data=b"\x00" * 32,
        ),
    )

    table.set_partitions(partitions)

    assert table.columnCount() == 8
    assert [table.horizontalHeaderItem(index).text() for index in range(8)] == [
        "Volume",
        "Layout",
        "Partitions-ID",
        "Name",
        "Typ",
        "Startposition",
        "Größe",
        "Systempartition",
    ]
    assert table.rowCount() == 2
    # The column shows the table slot number, the internal ID stays as UserRole.
    assert table.item(0, 0).text() == "Datenträger 0 Partition 0"
    assert table.item(1, 1).text() == "Einfach"
    assert table.item(0, 2).text() == "0"
    assert table.item(1, 2).text() == "1"
    assert table.item(0, 0).data(Qt.ItemDataRole.UserRole) == 7
    assert table.item(1, 0).data(Qt.ItemDataRole.UserRole) == 12
    assert table.item(0, 3).text() == "SYSTEM"
    assert table.item(0, 7).text() == "Ja - System"
    assert table.item(1, 7).text() == "Nein"

    for row in range(table.rowCount()):
        for column in range(table.columnCount()):
            assert table.item(row, column).flags() & Qt.ItemFlag.ItemIsEditable == Qt.ItemFlag.NoItemFlags


def test_partition_table_clears_and_replaces_rows() -> None:
    _app = QApplication.instance() or QApplication([])
    table = PartitionTableView()

    partition = PartitionEntry(
        partition_id=3,
        order=0,
        partition_number=0,
        is_system_partition=True,
        partition_type=0xFF,
        partition_type_name="Systempartition",
        partition_name="SYS",
        start_scsi_blocks=0x200,
        size_scsi_blocks=0x90,
        raw_data=b"\x00" * 32,
    )

    table.set_partitions((partition,))
    assert table.rowCount() == 1

    table.clear()
    assert table.rowCount() == 0


def test_main_window_places_partition_table_above_disk_view() -> None:
    _app = QApplication.instance() or QApplication([])
    from PySide6.QtCore import Qt
    from cmd_partitionscout.main_window import MainWindow

    window = MainWindow()

    # Spec 019: a vertical splitter holds the upper and the lower area.
    splitter = window.area_splitter
    assert window.centralWidget() is splitter
    assert splitter.orientation() == Qt.Orientation.Vertical
    assert splitter.count() == 2
    # Spec 014: the table is the first tab of the upper area.
    assert splitter.widget(0) is window.top_tabs
    assert window.top_tabs.widget(0) is window.partition_table_view
    assert splitter.widget(1) is window.bottom_area
    bottom_layout = window.bottom_area.layout()
    assert bottom_layout.itemAt(0).widget() is window.disk_view
    assert bottom_layout.itemAt(1).widget() is window.partition_legend

    window.close()


def test_partition_number_column_keeps_gaps_of_deleted_entries() -> None:
    _app = QApplication.instance() or QApplication([])
    table = PartitionTableView()

    partitions = tuple(
        PartitionEntry(
            partition_id=partition_id,
            order=order,
            partition_number=number,
            is_system_partition=number == 0,
            partition_type=0xFF if number == 0 else 0x01,
            partition_type_name="Systempartition" if number == 0 else "Native",
            partition_name=name,
            start_scsi_blocks=start,
            size_scsi_blocks=0x90,
            raw_data=b"\x00" * 32,
        )
        for order, (partition_id, number, name, start) in enumerate(
            ((1, 0, "SYSTEM", 0x200), (2, 3, "DATA", 0x290))
        )
    )

    table.set_partitions(partitions)

    assert [table.item(row, 2).text() for row in range(table.rowCount())] == ["0", "3"]
    assert [table.item(row, 0).text() for row in range(table.rowCount())] == [
        "Datenträger 0 Partition 0",
        "Datenträger 0 Partition 3",
    ]


def test_partition_table_is_empty_for_missing_partitions() -> None:
    _app = QApplication.instance() or QApplication([])
    table = PartitionTableView()

    table.set_partitions(())

    assert table.rowCount() == 0


def _three_partitions() -> tuple[PartitionEntry, ...]:
    return tuple(
        PartitionEntry(
            partition_id=10 + index,
            order=index,
            partition_number=index,
            is_system_partition=index == 0,
            partition_type=0xFF if index == 0 else 0x01,
            partition_type_name="Systempartition" if index == 0 else "Native",
            partition_name=name,
            start_scsi_blocks=index * 100,
            size_scsi_blocks=100,
            raw_data=b"\x00" * 32,
        )
        for index, name in enumerate(("SYSTEM", "A", "B"))
    )


def test_select_partition_id_selects_row_without_emitting() -> None:
    _app = QApplication.instance() or QApplication([])
    table = PartitionTableView()
    table.set_partitions(_three_partitions())
    emitted = []
    table.partition_selected.connect(emitted.append)

    table.select_partition_id(12)
    assert table.selected_partition_id() == 12
    assert {item.row() for item in table.selectedItems()} == {2}

    table.select_partition_id(10)
    assert table.selected_partition_id() == 10

    table.select_partition_id(None)
    assert table.selected_partition_id() is None
    table.select_partition_id(999)
    assert table.selected_partition_id() is None
    assert emitted == []


def test_user_row_click_emits_partition_id() -> None:
    from PySide6.QtTest import QTest

    app = QApplication.instance() or QApplication([])
    table = PartitionTableView()
    table.set_partitions(_three_partitions())
    table.resize(600, 200)
    table.show()
    app.processEvents()
    emitted = []
    table.partition_selected.connect(emitted.append)

    QTest.mouseClick(
        table.viewport(),
        Qt.MouseButton.LeftButton,
        pos=table.visualItemRect(table.item(1, 2)).center(),
    )

    assert emitted == [11]
    assert table.selected_partition_id() == 11
    table.close()


def test_refilling_or_clearing_drops_selection_without_emitting() -> None:
    _app = QApplication.instance() or QApplication([])
    table = PartitionTableView()
    table.set_partitions(_three_partitions())
    table.select_partition_id(11)
    emitted = []
    table.partition_selected.connect(emitted.append)

    table.set_partitions(_three_partitions())
    assert table.selected_partition_id() is None
    table.select_partition_id(11)
    table.clear()
    assert table.selected_partition_id() is None
    assert emitted == []


# --- Spec 029: remnants of deleted partitions ------------------------------

from PySide6.QtGui import QPalette  # noqa: E402

from cmd_partitionscout.partition_model import DeletedEntry  # noqa: E402
from cmd_partitionscout.partition_table_view import DELETED_ROLE  # noqa: E402


def _partition(partition_id: int, number: int, order: int, name: str) -> PartitionEntry:
    return PartitionEntry(partition_id, order, number, False, 0x01, "Native", name, 0x100 * number, 0x10, bytes(32))


def _remnant(number: int, name: str, start: int = 870, size: int = 1600) -> DeletedEntry:
    return DeletedEntry(number, name, start, size, 0x1000 + number * 32, bytes(32))


def _table_with_remnants() -> PartitionTableView:
    QApplication.instance() or QApplication([])
    table = PartitionTableView()
    table.set_partitions(
        (_partition(2, 4, 1, "VIERTE"), _partition(1, 1, 0, "ERSTE")),
        {1: (0, False), 2: (0, True)},
        (_remnant(5, "LETZTE", 3153, 342), _remnant(3, "DRITTE"), _remnant(7, "")),
    )
    return table


def _row(table: PartitionTableView, row: int) -> list[str]:
    return [table.item(row, column).text() for column in range(table.columnCount())]


def test_remnant_rows_follow_the_partitions_by_number() -> None:
    """T009, FR-003, research R4: columns, order, identifiers."""
    table = _table_with_remnants()

    assert table.rowCount() == 5
    assert [table.item(row, 3).text() for row in range(2)] == ["ERSTE", "VIERTE"]
    assert _row(table, 2) == ["–", "–", "3", "DRITTE", "gelöscht", "870", "1600", "–"]
    assert _row(table, 3) == ["–", "–", "5", "LETZTE", "gelöscht", "3153", "342", "–"]
    assert _row(table, 4)[3] == "–"
    for row in range(2, 5):
        assert table.item(row, 0).data(Qt.ItemDataRole.UserRole) is None
    assert [table.item(row, 0).data(DELETED_ROLE) for row in range(5)] == [None, None, 3, 5, 7]
    assert table.row_for_deleted_number(5) == 3
    assert table.row_for_deleted_number(4) is None
    assert table.row_for_partition_id(2) == 1


def test_remnant_rows_are_italic_dimmed_and_explained() -> None:
    """T009, FR-003: italic, muted text colour, tooltip."""
    table = _table_with_remnants()
    dimmed = table.palette().color(QPalette.ColorRole.PlaceholderText)
    for column in range(table.columnCount()):
        item = table.item(2, column)
        assert item.font().italic()
        assert item.foreground().color() == dimmed
        assert "gelöschten Partition" in item.toolTip()
    assert not table.item(0, 3).font().italic()
    assert table.item(0, 3).toolTip() == ""


def test_remnant_selection_signals() -> None:
    """T009, contracts „Tabellenansicht“: signals on selection by the user."""
    table = _table_with_remnants()
    partitions, remnants = [], []
    table.partition_selected.connect(partitions.append)
    table.deleted_entry_selected.connect(remnants.append)

    table.selectRow(2)
    assert partitions == [None] and remnants == [3]
    assert table.selected_partition_id() is None
    assert table.selected_deleted_number() == 3

    table.selectRow(0)
    assert partitions == [None, 1] and remnants == [3, None]
    assert table.selected_deleted_number() is None

    table.selectRow(1)
    assert partitions == [None, 1, 2] and remnants == [3, None]


def test_select_deleted_number_without_signal() -> None:
    """T009: programmatic selection sends nothing, unknown number clears."""
    table = _table_with_remnants()
    sent = []
    table.partition_selected.connect(sent.append)
    table.deleted_entry_selected.connect(sent.append)

    table.select_deleted_number(5)
    assert table.selected_deleted_number() == 5
    table.select_deleted_number(99)
    assert table.selected_deleted_number() is None
    table.select_deleted_number(3)
    table.select_partition_id(1)
    assert table.selected_partition_id() == 1
    assert sent == []


def test_set_partitions_without_remnants_is_unchanged() -> None:
    QApplication.instance() or QApplication([])
    table = PartitionTableView()
    table.set_partitions((_partition(1, 1, 0, "ERSTE"),))
    assert table.rowCount() == 1
    assert table.item(0, 0).data(DELETED_ROLE) is None
