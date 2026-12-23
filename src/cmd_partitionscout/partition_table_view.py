from __future__ import annotations

import logging

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPalette
from PySide6.QtWidgets import QAbstractItemView, QTableWidget, QTableWidgetItem

from cmd_partitionscout.item_delegate import ItemDelegate
from cmd_partitionscout.macos_look import soften_grid
from cmd_partitionscout.partition_model import DeletedEntry, PartitionEntry


logger = logging.getLogger(__name__)

# Spec 029: item role with the number of a remnant row (UserRole is None there).
DELETED_ROLE = Qt.ItemDataRole.UserRole + 1
DELETED_TYPE_TEXT = "gelöscht"
NO_VALUE = "–"
DELETED_TOOLTIP = ("Rest einer gelöschten Partition: Das Typ-Byte ist $00, Name, Start und Größe "
                   "stehen noch in der Partitionstabelle.")


class PartitionTableView(QTableWidget):
    """Partition table; rows are single-selectable (Spec 010 FR-018).

    ``partition_selected`` carries the internal partition ID of the row the
    user selected, or ``None``. Programmatic changes do not emit it.
    Spec 029: ``deleted_entry_selected`` carries the number of a selected
    remnant row, and ``None`` when the selection leaves a remnant row.
    """

    partition_selected = Signal(object)
    deleted_entry_selected = Signal(object)

    COLUMNS = (
        "Volume",
        "Layout",
        "Partitions-ID",
        "Name",
        "Typ",
        "Startposition",
        "Größe",
        "Systempartition",
    )

    def __init__(self) -> None:
        super().__init__(0, len(self.COLUMNS))
        self._updating_selection = False
        self._selected_deleted: int | None = None
        self.setHorizontalHeaderLabels(self.COLUMNS)
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.setSortingEnabled(False)
        # Display only apart from row selection: no focus frame on click,
        # no context menu, no header actions.
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu)
        self.verticalHeader().setVisible(False)
        self.horizontalHeader().setStretchLastSection(True)
        self.horizontalHeader().setSectionsMovable(False)
        self.horizontalHeader().setSectionsClickable(False)
        self.setAlternatingRowColors(True)
        self.setItemDelegate(ItemDelegate(self))
        soften_grid(self)
        self.itemSelectionChanged.connect(self._on_item_selection_changed)

    def set_partitions(
        self,
        partitions: tuple[PartitionEntry, ...] | list[PartitionEntry],
        volume_info: dict[int, tuple[int, bool]] | None = None,
        deleted: tuple[DeletedEntry, ...] | list[DeletedEntry] = (),
    ) -> None:
        """Show the partitions; ``volume_info`` maps a partition ID to
        ``(first disk index, spans several disks)`` (Spec 012 FR-023).

        Spec 029: remnants of deleted partitions follow as italic, dimmed rows
        ordered by number (research R4)."""
        volume_info = volume_info or {}
        ordered_partitions = sorted(partitions, key=lambda partition: partition.order)
        self._updating_selection = True
        try:
            self.setRowCount(0)
        finally:
            self._selected_deleted = None
            self._updating_selection = False

        for partition in ordered_partitions:
            if partition is None:
                continue

            row = self.rowCount()
            self.insertRow(row)

            # Shown number = slot in the CMD partition table (0 = system),
            # as on the drive; partition_id stays internal (UserRole).
            disk_index, spanned = volume_info.get(partition.partition_id, (0, False))
            values = (
                f"Datenträger {disk_index} Partition {partition.partition_number}",
                "Übergreifend" if spanned else "Einfach",
                str(partition.partition_number),
                partition.partition_name,
                partition.partition_type_name,
                str(partition.start_scsi_blocks),
                str(partition.size_scsi_blocks),
                "Ja - System" if partition.is_system_partition else "Nein",
            )

            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                item.setData(Qt.ItemDataRole.UserRole, partition.partition_id)
                self.setItem(row, column, item)

        dimmed = self.palette().color(QPalette.ColorRole.PlaceholderText)
        for entry in sorted(deleted, key=lambda entry: entry.partition_number):
            row = self.rowCount()
            self.insertRow(row)
            values = (
                NO_VALUE,
                NO_VALUE,
                str(entry.partition_number),
                entry.partition_name or NO_VALUE,
                DELETED_TYPE_TEXT,
                str(entry.start_scsi_blocks),
                str(entry.size_scsi_blocks),
                NO_VALUE,
            )
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                item.setData(Qt.ItemDataRole.UserRole, None)
                item.setData(DELETED_ROLE, entry.partition_number)
                font = item.font()
                font.setItalic(True)
                item.setFont(font)
                item.setForeground(dimmed)
                item.setToolTip(DELETED_TOOLTIP)
                self.setItem(row, column, item)

        self.resizeColumnsToContents()

    def clear(self) -> None:
        self._updating_selection = True
        try:
            self.setRowCount(0)
        finally:
            self._selected_deleted = None
            self._updating_selection = False

    def _row_for(self, role, value) -> int | None:
        for row in range(self.rowCount()):
            item = self.item(row, 0)
            if item is not None and item.data(role) == value:
                return row
        return None

    def row_for_partition_id(self, partition_id: int | None) -> int | None:
        if partition_id is None:
            return None
        return self._row_for(Qt.ItemDataRole.UserRole, partition_id)

    def row_for_deleted_number(self, number: int | None) -> int | None:
        """Row of the remnant with this number (Spec 029)."""
        if number is None:
            return None
        return self._row_for(DELETED_ROLE, number)

    def _selected_item(self) -> QTableWidgetItem | None:
        rows = {index.row() for index in self.selectionModel().selectedRows()}
        if len(rows) != 1:
            return None
        return self.item(rows.pop(), 0)

    def selected_partition_id(self) -> int | None:
        item = self._selected_item()
        return None if item is None else item.data(Qt.ItemDataRole.UserRole)

    def selected_deleted_number(self) -> int | None:
        """Number of the selected remnant row, or ``None`` (Spec 029)."""
        item = self._selected_item()
        return None if item is None else item.data(DELETED_ROLE)

    def _select_row(self, row: int | None) -> None:
        self._updating_selection = True
        try:
            if row is None:
                self.clearSelection()
            else:
                self.selectRow(row)
                item = self.item(row, 0)
                if item is not None:
                    self.scrollToItem(item)
        finally:
            self._selected_deleted = self.selected_deleted_number()
            self._updating_selection = False

    def select_partition_id(self, partition_id: int | None) -> None:
        """Select the row of this partition ID, or clear the selection."""
        self._select_row(self.row_for_partition_id(partition_id))

    def select_deleted_number(self, number: int | None) -> None:
        """Select the row of this remnant, or clear the selection (no signal)."""
        self._select_row(self.row_for_deleted_number(number))

    def _on_item_selection_changed(self) -> None:
        if self._updating_selection:
            return
        deleted = self.selected_deleted_number()
        self.partition_selected.emit(self.selected_partition_id())
        if deleted is not None or self._selected_deleted is not None:
            self._selected_deleted = deleted
            self.deleted_entry_selected.emit(deleted)
