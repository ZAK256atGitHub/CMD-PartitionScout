from __future__ import annotations

from PySide6.QtCore import QEvent, QRect, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPalette, QPen
from pathlib import Path

from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from cmd_partitionscout.disk_layout import (
    calculate_marker_pixel,
    calculate_pixel_width,
    calculate_relative_width,
    format_size,
)
from cmd_partitionscout.disk_model import CmdHdMarker, DiskPlaceholder, DiskList, VirtualDisk
from cmd_partitionscout.graphic_colors import GraphicColors
from cmd_partitionscout.partition_bar import PartitionBarWidget, widget_colors
from cmd_partitionscout.partition_layout import DiskSegment, build_segments, total_blocks_for_size


# Spec 020: taller bar so three text lines fit below the coloured strip.
PLACEHOLDER_HEIGHT = 80
INFORMATION_WIDTH = 220
MINIMUM_PLACEHOLDER_WIDTH = 20
ROW_MARGIN = 6
# Spec 014: frame of the marked information panel.
MARK_FRAME_WIDTH = 2


def row_palette(colors: GraphicColors) -> QPalette:
    """Palette of the disk rows in the style of a disk management console (Spec 020).

    Only the own roles are set, so all others, such as the highlight, keep
    following the system. No widget below may have a style sheet: it would
    cut its children off from later palette changes (Spec 041).
    """
    palette = QPalette()
    for role in (QPalette.ColorRole.Window, QPalette.ColorRole.Base):
        palette.setColor(role, QColor(colors.row_background))
    for role in (QPalette.ColorRole.WindowText, QPalette.ColorRole.Text, QPalette.ColorRole.ButtonText):
        palette.setColor(role, QColor(colors.text))
    return palette


def _paint_frame(painter: QPainter, rect: QRect, width: int, color: QColor) -> None:
    """Frame inside ``rect``, with sharp corners at every pixel ratio."""
    inner = rect.height() - 2 * width
    painter.fillRect(QRect(rect.left(), rect.top(), rect.width(), width), color)
    painter.fillRect(QRect(rect.left(), rect.bottom() + 1 - width, rect.width(), width), color)
    painter.fillRect(QRect(rect.left(), rect.top() + width, width, inner), color)
    painter.fillRect(QRect(rect.right() + 1 - width, rect.top() + width, width, inner), color)


def disk_segments(disk: VirtualDisk) -> tuple[DiskSegment, ...]:
    """Segments of a disk; empty unless a partition table was read successfully.

    Segments prepared for a disk set (Spec 012) take precedence.
    """
    if disk.segments is not None:
        return tuple(disk.segments)
    result = disk.partition_table_result
    if getattr(result, "status", None) != "success":
        return ()
    return build_segments(getattr(result, "partitions", ()), disk.size_bytes)


class MarkerLineWidget(QWidget):
    """Red CMD-HD line over the bar."""

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        try:
            painter.fillRect(self.rect(), QColor(widget_colors(self).marker))
        finally:
            painter.end()


class DiskPlaceholderWidget(QWidget):
    """Grey disk block with the partition bar and the CMD-HD marker on top.

    The widget is positioned by its parent ``DiskGraphicArea`` via ``setGeometry``
    only, so it never feeds a minimum width back into the window layout.
    """

    def __init__(
        self,
        parent: QWidget | None = None,
        marker_state: CmdHdMarker | None = None,
        segments: tuple[DiskSegment, ...] = (),
        total_blocks: int = 0,
        file_size_bytes: int | None = None,
    ) -> None:
        super().__init__(parent)
        self.marker_state = marker_state if marker_state is not None else CmdHdMarker()

        self.partition_bar = PartitionBarWidget(self)
        self.partition_bar.set_segments(segments, total_blocks, file_size_bytes)

        self.marker = MarkerLineWidget(self)
        # Clicks on the marker line reach the partition block below it.
        self.marker.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.marker.setVisible(False)
        self._update_children()

    def set_marker_position(self, relative_position: float | None) -> None:
        self.marker_state.relative_position = relative_position
        self._update_children()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._update_children()

    def paintEvent(self, event) -> None:
        colors = widget_colors(self)
        painter = QPainter(self)
        try:
            if self.partition_bar.segments:
                # Spec 020: the gaps between the blocks show the row colour.
                painter.fillRect(self.rect(), QColor(colors.row_background))
            else:
                painter.fillRect(self.rect(), QColor(colors.empty_bar))
                _paint_frame(painter, self.rect(), 1, QColor(colors.empty_bar_border))
        finally:
            painter.end()

    def _update_children(self) -> None:
        self.partition_bar.setGeometry(self.rect())
        state = self.marker_state
        # Inside the block that holds the marker position (Spec 010 FR-008);
        # file-proportional when no partition blocks are drawn.
        pixel_x = self.partition_bar.marker_pixel(state.relative_position, self.width())
        if pixel_x is None:
            pixel_x = calculate_marker_pixel(state.relative_position, self.width())
        if pixel_x is None:
            state.pixel_x = None
            state.visible = False
            self.marker.setVisible(False)
            return
        state.pixel_x = min(pixel_x, max(0, self.width() - 2))
        state.visible = True
        self.marker.setGeometry(state.pixel_x, 0, 2, self.height())
        self.marker.setVisible(True)
        self.marker.raise_()


class DiskGraphicArea(QWidget):
    """Right-hand graphic area of a disk row.

    It takes all remaining row width but reports a minimum width of 0, and sizes
    the placeholder from its own current width, so the placeholder can never
    enlarge the row, the disk view or the main window.
    """

    def __init__(self, disk: VirtualDisk, maximum_size_bytes: int) -> None:
        super().__init__()
        self._disk = disk
        self._maximum_size_bytes = maximum_size_bytes
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setFixedHeight(PLACEHOLDER_HEIGHT)
        self.placeholder = DiskPlaceholderWidget(
            self,
            disk.cmd_hd_marker,
            disk_segments(disk),
            total_blocks_for_size(disk.shown_size_bytes),
            disk.size_bytes,
        )

    def sizeHint(self) -> QSize:
        return QSize(0, PLACEHOLDER_HEIGHT)

    def minimumSizeHint(self) -> QSize:
        return QSize(0, PLACEHOLDER_HEIGHT)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self.update_placeholder()

    def update_placeholder(self) -> None:
        pixel_width = calculate_pixel_width(
            self.width(),
            self._disk.shown_size_bytes,
            self._maximum_size_bytes,
            minimum_width=MINIMUM_PLACEHOLDER_WIDTH,
        )
        self._disk.placeholder.pixel_width = pixel_width
        self.placeholder.setGeometry(0, 0, pixel_width, self.height())
        self.placeholder.setVisible(pixel_width > 0)


class DriveIconWidget(QWidget):
    """Small self-drawn hard disk symbol in front of the disk title (Spec 020)."""

    ICON_WIDTH = 18
    ICON_HEIGHT = 14

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setFixedSize(self.ICON_WIDTH, self.ICON_HEIGHT)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        try:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            body = QRectF(0.5, 3.5, self.width() - 1, self.height() - 6)
            painter.setPen(QPen(QColor("#505050"), 1))
            painter.setBrush(QColor("#b4b4b4"))
            painter.drawRoundedRect(body, 2, 2)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor("#505050"))
            painter.drawRect(QRectF(body.left() + 3, body.top() + 2.5, body.width() - 10, 2))
            painter.setBrush(QColor("#2fa83a"))
            painter.drawEllipse(QRectF(body.right() - 4.5, body.bottom() - 4, 2.5, 2.5))
        finally:
            painter.end()


class DiskInformationFrame(QFrame):
    """Left information area with a constant preferred width for every row.

    A left click emits ``clicked``; ``set_marked`` frames the box (Spec 014).
    """

    clicked = Signal()

    def __init__(self) -> None:
        super().__init__()
        self._marked = False
        self.set_marked(False)

    @property
    def marked(self) -> bool:
        return self._marked

    def set_marked(self, marked: bool) -> None:
        self._marked = marked
        # The content moves inside the frame.
        margin = MARK_FRAME_WIDTH if marked else 0
        self.setContentsMargins(margin, margin, margin, margin)
        self.update()

    def paintEvent(self, event) -> None:
        # Spec 020: grey panel; the Spec 014 frame is added while marked.
        painter = QPainter(self)
        try:
            painter.fillRect(self.rect(), QColor(widget_colors(self).information_background))
            if self._marked:
                highlight = self.palette().color(QPalette.ColorRole.Highlight)
                _paint_frame(painter, self.rect(), MARK_FRAME_WIDTH, highlight)
        finally:
            painter.end()

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
            event.accept()
            return
        super().mousePressEvent(event)

    def sizeHint(self) -> QSize:
        return QSize(INFORMATION_WIDTH, super().sizeHint().height())

    def minimumSizeHint(self) -> QSize:
        return QSize(0, super().minimumSizeHint().height())


class DiskRowWidget(QWidget):
    def __init__(self, disk: VirtualDisk, maximum_size_bytes: int) -> None:
        super().__init__()
        self.setMinimumHeight(110)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        # Spec 020: the information panel fills the row height on the left,
        # the bar sits on the right; one pixel at the bottom stays free for
        # the separator line.
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, ROW_MARGIN, 1)
        layout.setSpacing(ROW_MARGIN)

        information = DiskInformationFrame()
        self.information = information
        information.setFrameShape(QFrame.Shape.NoFrame)
        information.setMaximumWidth(INFORMATION_WIDTH)
        information.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)
        information_layout = QVBoxLayout(information)
        information_layout.setContentsMargins(10, 10, 10, 10)

        title = QLabel(f"Datenträger {disk.disk_number}")
        title_font = title.font()
        title_font.setBold(True)
        title.setFont(title_font)
        address_label = QLabel(f"ID {disk.scsi_id} · LUN {disk.lun}")
        file_name = disk.file_name or Path(disk.path).name
        name_label = QLabel(file_name)
        name_label.setToolTip(file_name)
        name_label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        if disk.missing:
            size_text = f"Bereich: {format_size(disk.shown_size_bytes)}" if disk.shown_size_bytes else ""
        else:
            size_text = format_size(disk.size_bytes)

        self.icon = DriveIconWidget(information)
        title_layout = QHBoxLayout()
        title_layout.setContentsMargins(0, 0, 0, 0)
        title_layout.setSpacing(6)
        title_layout.addWidget(self.icon)
        title_layout.addWidget(title)
        title_layout.addStretch()
        information_layout.addLayout(title_layout)
        information_layout.addWidget(address_label)
        information_layout.addWidget(name_label)
        size_label = QLabel(size_text)
        if size_text:
            information_layout.addWidget(size_label)
        # Notes (Spec 012 FR-013): short text in the row, details as tooltip.
        self._note_labels: list[tuple[QLabel, bool]] = []
        for note in disk.notes:
            # Spec 015: neutral notes without "⚠" in grey.
            warning = getattr(note, "warning", True)
            note_label = QLabel(f"⚠ {note.short}" if warning else note.short)
            self._note_labels.append((note_label, warning))
            note_label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
            information_layout.addWidget(note_label)
        if disk.notes:
            information.setToolTip("\n".join(note.detail for note in disk.notes))
        information_layout.addStretch()

        layout.addWidget(information)

        self.graphic_area = DiskGraphicArea(disk, maximum_size_bytes)
        self.placeholder = self.graphic_area.placeholder
        layout.addWidget(self.graphic_area, 0, Qt.AlignmentFlag.AlignVCenter)
        # Rows with more information lines (Spec 012 FR-013) grow instead of
        # squeezing their labels; the scroll area keeps this minimum.
        self.setMinimumHeight(max(110, layout.sizeHint().height()))

    def set_colors(self, colors: GraphicColors) -> None:
        """Colour the notes; everything else is painted or inherits its palette."""
        for label, warning in self._note_labels:
            palette = QPalette()
            color = colors.warning_note if warning else colors.neutral_note
            palette.setColor(QPalette.ColorRole.WindowText, QColor(color))
            label.setPalette(palette)

    def paintEvent(self, event) -> None:
        # Spec 020: thin separator line below every row.
        painter = QPainter(self)
        try:
            painter.setPen(QPen(QColor(widget_colors(self).row_separator), 1))
            y = self.height() - 1
            painter.drawLine(0, y, self.width() - 1, y)
        finally:
            painter.end()


class DiskView(QWidget):
    """Disk rows plus the shared single selection of partition blocks.

    ``selection_changed`` carries the key of the selected segment
    (``("partition", partition_id)`` or ``("free", start_block)``) or ``None``.

    Independent of it, one disk row can be marked (Spec 014); a click on the
    information box of a row marks it and emits ``disk_clicked``.
    """

    selection_changed = Signal(object)
    disk_clicked = Signal(int)

    def __init__(self) -> None:
        super().__init__()
        self._disk_list = DiskList()
        self._partition_bars: list[PartitionBarWidget] = []
        self._selected_key: tuple | None = None
        self._deleted_ranges: dict[int, tuple[int, int]] | None = None
        self._marked_disk_index: int | None = None

        self._rows: list[DiskRowWidget] = []

        # Spec 012 FR-014: the rows scroll vertically; the bar width keeps
        # following the window, so there is never a horizontal scroll bar.
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        self.scroll_area = QScrollArea(self)
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.rows_container = QWidget()
        self.rows_container.setAutoFillBackground(True)
        self.scroll_area.setWidget(self.rows_container)
        outer.addWidget(self.scroll_area)

        self.rows_layout = QVBoxLayout(self.rows_container)
        # The container must keep the height of all rows, otherwise the
        # scroll area squeezes the fixed-height rows on top of each other.
        self.rows_layout.setSizeConstraint(QVBoxLayout.SizeConstraint.SetMinimumSize)
        self.rows_layout.setContentsMargins(0, 0, 0, 0)
        self.rows_layout.setSpacing(0)
        self.rows_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self._apply_colors()

    def changeEvent(self, event) -> None:
        super().changeEvent(event)
        # Spec 041: recolour the existing rows, so that selection, mark and
        # scroll position stay. The event may arrive before the rows exist.
        if event.type() == QEvent.Type.PaletteChange and hasattr(self, "rows_container"):
            self._apply_colors()

    def _apply_colors(self) -> None:
        colors = widget_colors(self)
        self.rows_container.setPalette(row_palette(colors))
        for row in self._rows:
            row.set_colors(colors)

    @property
    def disk_count(self) -> int:
        return len(self._disk_list.disks)

    @property
    def disks(self) -> list[VirtualDisk]:
        return self._disk_list.disks

    def set_disks(self, disks: list[VirtualDisk]) -> None:
        for disk in disks:
            self._ensure_placeholder(disk)
        self._disk_list.replace_all(disks)
        self._rebuild()

    def add_disk(self, disk: VirtualDisk) -> None:
        self._ensure_placeholder(disk)
        self._disk_list.add(disk)
        self._rebuild()

    def remove_disk(self, disk: VirtualDisk) -> None:
        self._disk_list.remove(disk)
        self._rebuild()

    @staticmethod
    def _ensure_placeholder(disk: VirtualDisk) -> None:
        if disk.placeholder is None:
            disk.placeholder = DiskPlaceholder()

    def clear(self) -> None:
        self.set_disks([])

    @property
    def partition_bars(self) -> list[PartitionBarWidget]:
        return list(self._partition_bars)

    @property
    def selected_key(self) -> tuple | None:
        return self._selected_key

    def select_key(self, key: tuple | None) -> None:
        """Select one segment in all bars; unknown keys clear the selection."""
        if key is not None and not any(key in bar.segment_keys() for bar in self._partition_bars):
            key = None
        if key is not None:
            # Spec 029: selecting a block ends the outline of a remnant.
            self.show_deleted_ranges(None)
        for bar in self._partition_bars:
            bar.set_selected_key(key)
        if key != self._selected_key:
            self._selected_key = key
            self.selection_changed.emit(key)

    def clear_selection(self) -> None:
        self.show_deleted_ranges(None)
        self.select_key(None)

    @property
    def deleted_ranges(self) -> dict[int, tuple[int, int]] | None:
        return self._deleted_ranges

    def show_deleted_ranges(self, ranges: dict[int, tuple[int, int]] | None) -> None:
        """Spec 029: outline the former area of a remnant in its disk rows."""
        self._deleted_ranges = ranges
        for index, bar in enumerate(self._partition_bars):
            bar.set_deleted_range(None if ranges is None else ranges.get(index))
        if ranges:
            first = min(ranges)
            if 0 <= first < len(self._rows):
                self.scroll_area.ensureWidgetVisible(self._rows[first], 0, 0)

    def ensure_key_visible(self, key: tuple | None) -> None:
        """Scroll to the first row whose bar holds ``key`` (Spec 012 FR-022)."""
        if key is None:
            return
        for row, bar in zip(self._rows, self._partition_bars, strict=True):
            if key in bar.segment_keys():
                self.scroll_area.ensureWidgetVisible(row, 0, 0)
                return

    @property
    def marked_disk_index(self) -> int | None:
        return self._marked_disk_index

    def mark_disk(self, index: int | None, scroll: bool = True) -> None:
        """Frame the information box of one row; unknown indexes clear it."""
        if index is not None and not 0 <= index < len(self._rows):
            index = None
        self._marked_disk_index = index
        for number, row in enumerate(self._rows):
            row.information.set_marked(number == index)
        if index is not None and scroll:
            self.scroll_area.ensureWidgetVisible(self._rows[index], 0, 0)

    def _on_information_clicked(self, index: int) -> None:
        self.mark_disk(index, scroll=False)
        self.disk_clicked.emit(index)

    def _rebuild(self) -> None:
        # Opening, closing or replacing disks always drops the selection.
        had_selection = self._selected_key is not None
        self._selected_key = None
        self._deleted_ranges = None
        self._marked_disk_index = None
        self._partition_bars = []
        self._rows = []

        while self.rows_layout.count():
            item = self.rows_layout.takeAt(0)
            widget = item.widget() if item is not None else None
            if widget is not None:
                widget.deleteLater()

        maximum_size = self._disk_list.maximum_size_bytes
        colors = widget_colors(self)
        for disk in self._disk_list.disks:
            disk.placeholder.relative_width = calculate_relative_width(disk.size_bytes, maximum_size)
            row = DiskRowWidget(disk, maximum_size)
            bar = row.placeholder.partition_bar
            bar.segment_clicked.connect(self.select_key)
            index = len(self._rows)
            row.information.clicked.connect(lambda index=index: self._on_information_clicked(index))
            self._partition_bars.append(bar)
            self._rows.append(row)
            row.set_colors(colors)
            self.rows_layout.addWidget(row)

        self.rows_layout.addStretch()
        if had_selection:
            self.selection_changed.emit(None)
