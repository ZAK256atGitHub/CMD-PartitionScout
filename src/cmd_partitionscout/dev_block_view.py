"""Tab "DevBlock": fields, drive list and hex dump of the configuration
block (Spec 014, contracts/dev-block-view.md)."""

from __future__ import annotations

from collections.abc import Iterable, Sequence

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QBrush, QColor, QFont, QFontDatabase, QTextCursor
from PySide6.QtWidgets import (
    QAbstractItemView,
    QLabel,
    QPlainTextEdit,
    QSplitter,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from cmd_partitionscout.dev_block import (
    CONFIG_BLOCK_OFFSET,
    CONFIG_BLOCK_SIZE,
    DRIVE_MAP_END_OFFSET,
    DRIVE_MAP_OFFSET,
    ERROR,
    PARAMETER_GROUP,
    RESERVED_NONZERO,
    SEVERITY_ERROR,
    SEVERITY_MUTED,
    SIGNATURE_GROUP,
    UNKNOWN,
    DevBlock,
    DevBlockField,
    DriveRow,
    build_drive_rows,
)
from cmd_partitionscout.disk_layout import format_size
from cmd_partitionscout.disk_set import BLOCK_SIZE, DiskLayout
from cmd_partitionscout.item_delegate import ERROR_COLOR, MUTED_COLOR, ItemDelegate
from cmd_partitionscout.macos_look import soften_grid


MISSING_MESSAGE = "Kein CMD-HD-Konfigurationsblock gefunden"
HIGHLIGHT_COLOR = QColor("#ffd54f")
OFFSETS_ROLE = Qt.ItemDataRole.UserRole
SUMMARY_ROLE = Qt.ItemDataRole.UserRole + 1

BYTES_PER_LINE = 16
HEX_COLUMN = 7            # "$0400  "
ASCII_COLUMN = HEX_COLUMN + BYTES_PER_LINE * 3 - 1 + 2
LINE_LENGTH = ASCII_COLUMN + BYTES_PER_LINE + 1   # including the newline


def hex_dump_text(raw: bytes) -> str:
    """32 lines of 16 bytes: address, hex values and ASCII column."""
    lines = []
    for start in range(0, len(raw), BYTES_PER_LINE):
        chunk = raw[start:start + BYTES_PER_LINE]
        hex_part = " ".join(f"{value:02X}" for value in chunk)
        ascii_part = "".join(chr(value) if 0x20 <= value <= 0x7E else "." for value in chunk)
        lines.append(f"${CONFIG_BLOCK_OFFSET + start:04X}  {hex_part}  {ascii_part}")
    return "\n".join(lines)


def _offset_text(item: DevBlockField) -> str:
    if item.length <= 0:
        return ""
    if item.length == 1:
        return f"${item.offset:04X}"
    return f"${item.offset:04X}–${item.offset + item.length - 1:04X}"


def _raw_text(raw: bytes) -> str:
    text = raw[:BYTES_PER_LINE].hex(" ").upper()
    return text + " …" if len(raw) > BYTES_PER_LINE else text


class DevBlockView(QWidget):
    """Field tree, drive list and hex dump; display only.

    ``disk_selected`` carries the disk index of the drive row the user
    selected, or ``None``. Programmatic changes do not emit it.
    """

    disk_selected = Signal(object)

    TREE_COLUMNS = ("Feld", "Offset", "Roh", "Wert")
    TABLE_COLUMNS = (
        "Slot",
        "Offset",
        "Byte",
        "ID",
        "LUN",
        "Start",
        "Ende",
        "Blöcke",
        "Größe",
        "Datei",
        "Dateigröße",
        "Status",
    )

    def __init__(self) -> None:
        super().__init__()
        self._updating = False
        self._rows: tuple[DriveRow, ...] = ()
        self._highlighted: tuple[int, ...] = ()
        self._emitted_disk: int | None = None

        self.field_tree = QTreeWidget()
        self.field_tree.setColumnCount(len(self.TREE_COLUMNS))
        self.field_tree.setHeaderLabels(self.TREE_COLUMNS)
        self.field_tree.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.field_tree.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.field_tree.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.field_tree.setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu)
        self.field_tree.setAlternatingRowColors(True)
        self.field_tree.setItemDelegate(ItemDelegate(self.field_tree))

        self.drive_table = QTableWidget(0, len(self.TABLE_COLUMNS))
        self.drive_table.setHorizontalHeaderLabels(self.TABLE_COLUMNS)
        self.drive_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.drive_table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.drive_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.drive_table.setSortingEnabled(False)
        self.drive_table.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.drive_table.setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu)
        self.drive_table.verticalHeader().setVisible(False)
        self.drive_table.horizontalHeader().setStretchLastSection(True)
        self.drive_table.horizontalHeader().setSectionsMovable(False)
        self.drive_table.horizontalHeader().setSectionsClickable(False)
        self.drive_table.setAlternatingRowColors(True)
        self.drive_table.setItemDelegate(ItemDelegate(self.drive_table))
        soften_grid(self.drive_table)

        self.hex_view = QPlainTextEdit()
        self.hex_view.setReadOnly(True)
        self.hex_view.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.hex_view.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))
        self.hex_view.setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu)

        self.message_label = QLabel(MISSING_MESSAGE)
        self.message_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        left = QSplitter(Qt.Orientation.Vertical)
        left.addWidget(self.field_tree)
        left.addWidget(self.drive_table)
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        self.splitter.addWidget(left)
        self.splitter.addWidget(self.hex_view)
        self.splitter.setStretchFactor(0, 3)
        self.splitter.setStretchFactor(1, 2)

        self.stack = QStackedWidget()
        self.stack.addWidget(QWidget())          # 0: empty
        self.stack.addWidget(self.message_label) # 1: no configuration block
        self.stack.addWidget(self.splitter)      # 2: content
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.stack)

        self.field_tree.itemSelectionChanged.connect(self._on_field_selection_changed)
        self.drive_table.itemSelectionChanged.connect(self._on_drive_selection_changed)

    # --- content -------------------------------------------------------------

    def set_dev_block(self, dev_block: DevBlock, layouts: Sequence[DiskLayout] = ()) -> None:
        self._updating = True
        try:
            self._fill_tree(dev_block)
            self._rows = build_drive_rows(dev_block, layouts)
            self._fill_table()
            self.hex_view.setPlainText(hex_dump_text(dev_block.raw))
            self._emitted_disk = None
            self._set_highlight(())
        finally:
            self._updating = False
        self.stack.setCurrentIndex(2)

    def show_missing(self) -> None:
        self.clear()
        self.stack.setCurrentIndex(1)

    def clear(self) -> None:
        self._updating = True
        try:
            self.field_tree.clear()
            self.drive_table.setRowCount(0)
            self.hex_view.clear()
            self._rows = ()
            self._emitted_disk = None
            self._set_highlight(())
        finally:
            self._updating = False
        self.stack.setCurrentIndex(0)

    @property
    def rows(self) -> tuple[DriveRow, ...]:
        return self._rows

    def highlighted_offsets(self) -> tuple[int, ...]:
        return self._highlighted

    def _fill_tree(self, dev_block: DevBlock) -> None:
        self.field_tree.clear()

        header = self._group_item("System-Header")
        for entry in dev_block.os_entries:
            title = f"{entry.title} (leer)" if entry.empty else entry.title
            entry_item = QTreeWidgetItem([title, f"${entry.base:04X}–${entry.base + 0x3F:04X}", "", ""])
            header.addChild(entry_item)
            for item in entry.fields:
                entry_item.addChild(self._field_item(item))
            entry_item.setData(0, OFFSETS_ROLE, tuple(range(entry.base, entry.base + 0x40)))
            entry_item.setExpanded(not entry.empty)
        header.setData(0, OFFSETS_ROLE, tuple(range(CONFIG_BLOCK_OFFSET, DRIVE_MAP_OFFSET)))

        drive_map = self._group_item("Laufwerkstabelle")
        for item in dev_block.summary_fields():
            drive_map.addChild(self._field_item(item))
        drive_map.setData(0, OFFSETS_ROLE, tuple(range(DRIVE_MAP_OFFSET, DRIVE_MAP_END_OFFSET)))

        for name in (PARAMETER_GROUP, SIGNATURE_GROUP):
            group = self._group_item(name)
            offsets: set[int] = set()
            for item in dev_block.fields:
                if item.group == name:
                    group.addChild(self._field_item(item))
                    offsets.update(item.byte_offsets)
            group.setData(0, OFFSETS_ROLE, tuple(sorted(offsets)))

        for group_item in self._top_level_items():
            group_item.setExpanded(True)
        for column in range(len(self.TREE_COLUMNS)):
            self.field_tree.resizeColumnToContents(column)

    def _group_item(self, name: str) -> QTreeWidgetItem:
        item = QTreeWidgetItem([name, "", "", ""])
        font = item.font(0)
        font.setBold(True)
        item.setFont(0, font)
        self.field_tree.addTopLevelItem(item)
        return item

    def _field_item(self, field: DevBlockField) -> QTreeWidgetItem:
        item = QTreeWidgetItem([field.name, _offset_text(field), _raw_text(field.raw), field.value_text])
        item.setData(0, OFFSETS_ROLE, tuple(field.byte_offsets))
        item.setData(0, SUMMARY_ROLE, field.summary)
        tooltip = "\n".join(
            part for part in (field.tooltip, field.raw.hex(" ").upper() if len(field.raw) > BYTES_PER_LINE else "")
            if part
        )
        for column in range(len(self.TREE_COLUMNS)):
            if tooltip:
                item.setToolTip(column, tooltip)
            if field.state == UNKNOWN:
                item.setForeground(column, QBrush(MUTED_COLOR))
                font = item.font(column)
                font.setItalic(True)
                item.setFont(column, font)
            elif field.state in (RESERVED_NONZERO, ERROR):
                item.setForeground(column, QBrush(ERROR_COLOR))
        return item

    def _fill_table(self) -> None:
        self.drive_table.setRowCount(0)
        for index, row in enumerate(self._rows):
            table_row = self.drive_table.rowCount()
            self.drive_table.insertRow(table_row)
            for column, value in enumerate(self._row_values(row)):
                item = QTableWidgetItem(value)
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                item.setData(OFFSETS_ROLE, index)
                if row.tooltip:
                    item.setToolTip(row.tooltip)
                if row.severity == SEVERITY_ERROR:
                    item.setForeground(QBrush(ERROR_COLOR))
                elif row.severity == SEVERITY_MUTED:
                    item.setForeground(QBrush(MUTED_COLOR))
                self.drive_table.setItem(table_row, column, item)
        self.drive_table.resizeColumnsToContents()

    @staticmethod
    def _row_values(row: DriveRow) -> tuple[str, ...]:
        slot = row.slot

        def text(value) -> str:
            return "" if value is None else str(value)

        blocks = slot.blocks if slot is not None else None
        if row.file_size_bytes is not None:
            file_size = format_size(row.file_size_bytes)
        elif row.disk_index is not None:
            file_size = "fehlt"
        else:
            file_size = ""
        return (
            "–" if slot is None else str(slot.slot),
            "–" if slot is None else f"${DRIVE_MAP_OFFSET + slot.slot:04X}",
            "–" if slot is None else f"${slot.raw_byte:02X}",
            text(row.scsi_id),
            text(row.lun),
            text(row.start_block),
            text(slot.end_block if slot is not None else None),
            text(blocks),
            "" if blocks is None else format_size(blocks * BLOCK_SIZE),
            row.file_name,
            file_size,
            row.status_text,
        )

    # --- selection -----------------------------------------------------------

    def select_disk_index(self, index: int | None) -> None:
        """Select the first drive row of this disk, or clear the drive list."""
        self._updating = True
        try:
            table_row = None
            if index is not None:
                table_row = next(
                    (number for number, row in enumerate(self._rows) if row.disk_index == index),
                    None,
                )
            if table_row is None:
                self.drive_table.clearSelection()
                self._emitted_disk = None
                if not self.field_tree.selectedItems():
                    self._set_highlight(())
            else:
                self.field_tree.clearSelection()
                self._select_drive_row(table_row)
                self._emitted_disk = index
                self._set_highlight(self._row_offsets(table_row))
        finally:
            self._updating = False

    def select_slot(self, slot: int) -> None:
        """Select the row of a drive map slot like a user would (Spec 017).

        Highlights its bytes and emits ``disk_selected`` with its disk (or
        ``None``) through the normal selection handler.
        """
        table_row = next(
            (number for number, row in enumerate(self._rows)
             if row.slot is not None and row.slot.slot == slot),
            None,
        )
        if table_row is None:
            return
        self._select_drive_row(table_row)

    def _select_drive_row(self, table_row: int) -> None:
        self.drive_table.selectRow(table_row)
        item = self.drive_table.item(table_row, 0)
        if item is not None:
            self.drive_table.scrollToItem(item)

    def _top_level_items(self) -> list[QTreeWidgetItem]:
        items = (self.field_tree.topLevelItem(index) for index in range(self.field_tree.topLevelItemCount()))
        return [item for item in items if item is not None]

    def select_field(self, offset: int) -> None:
        """Select the first field holding ``offset`` like a user would (Spec 017)."""
        item = self._field_item_at(offset)
        if item is None:
            return
        parent = item.parent()
        while parent is not None:
            parent.setExpanded(True)
            parent = parent.parent()
        self.field_tree.setCurrentItem(item)
        item.setSelected(True)
        self.field_tree.scrollToItem(item)

    def _field_item_at(self, offset: int) -> QTreeWidgetItem | None:
        pending = self._top_level_items()
        while pending:
            item = pending.pop(0)
            children = [child for index in range(item.childCount()) if (child := item.child(index)) is not None]
            if not children and not item.data(0, SUMMARY_ROLE) and offset in (item.data(0, OFFSETS_ROLE) or ()):
                return item
            pending[0:0] = children
        return None

    def selected_row(self) -> DriveRow | None:
        rows = {index.row() for index in self.drive_table.selectionModel().selectedRows()}
        if len(rows) != 1:
            return None
        return self._rows[rows.pop()]

    def _row_offsets(self, table_row: int) -> tuple[int, ...]:
        slot = self._rows[table_row].slot
        return () if slot is None else slot.byte_offsets

    def _on_field_selection_changed(self) -> None:
        if self._updating:
            return
        items = self.field_tree.selectedItems()
        offsets: tuple[int, ...] = ()
        if items:
            offsets = tuple(items[0].data(0, OFFSETS_ROLE) or ())
            self._updating = True
            try:
                self.drive_table.clearSelection()
            finally:
                self._updating = False
            if self._emitted_disk is not None:
                self._emitted_disk = None
                self.disk_selected.emit(None)
        self._set_highlight(offsets)

    def _on_drive_selection_changed(self) -> None:
        if self._updating:
            return
        rows = {index.row() for index in self.drive_table.selectionModel().selectedRows()}
        table_row = rows.pop() if len(rows) == 1 else None
        if table_row is not None:
            self._updating = True
            try:
                self.field_tree.clearSelection()
            finally:
                self._updating = False
        disk_index = None if table_row is None else self._rows[table_row].disk_index
        self._set_highlight(() if table_row is None else self._row_offsets(table_row))
        self._emitted_disk = disk_index
        self.disk_selected.emit(disk_index)

    # --- hex highlighting ----------------------------------------------------

    def _set_highlight(self, offsets: Iterable[int]) -> None:
        offsets = tuple(sorted(
            offset for offset in set(offsets)
            if CONFIG_BLOCK_OFFSET <= offset < CONFIG_BLOCK_OFFSET + CONFIG_BLOCK_SIZE
        ))
        self._highlighted = offsets
        if not self.hex_view.toPlainText():
            self.hex_view.setExtraSelections([])
            return
        document = self.hex_view.document()
        selections = []
        for offset in offsets:
            relative = offset - CONFIG_BLOCK_OFFSET
            line, column = divmod(relative, BYTES_PER_LINE)
            for start, length in (
                (HEX_COLUMN + column * 3, 2),
                (ASCII_COLUMN + column, 1),
            ):
                selection = QTextEdit.ExtraSelection()
                cursor = QTextCursor(document)
                cursor.setPosition(line * LINE_LENGTH + start)
                cursor.setPosition(line * LINE_LENGTH + start + length, QTextCursor.MoveMode.KeepAnchor)
                selection.cursor = cursor
                selection.format.setBackground(QBrush(HIGHLIGHT_COLOR))
                selection.format.setForeground(QBrush(QColor("#000000")))
                selection.format.setFontWeight(QFont.Weight.Bold)
                selections.append(selection)
        self.hex_view.setExtraSelections(selections)
        if offsets:
            line = (offsets[0] - CONFIG_BLOCK_OFFSET) // BYTES_PER_LINE
            cursor = QTextCursor(document)
            cursor.setPosition(line * LINE_LENGTH)
            self.hex_view.setTextCursor(cursor)
            self.hex_view.ensureCursorVisible()
