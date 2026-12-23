"""Partition blocks inside the disk placeholder and the colour legend (Spec 010, 016)."""

from __future__ import annotations

from collections.abc import Sequence

from PySide6.QtCore import QEvent, QPoint, QRect, QSize, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QFontMetrics, QPainter, QPalette, QPen
from PySide6.QtWidgets import QToolTip, QWidget

from cmd_partitionscout.graphic_colors import GraphicColors, graphic_colors
from cmd_partitionscout.item_delegate import is_dark
from cmd_partitionscout.partition_layout import (
    BLOCK_GAP,
    MIN_BLOCK_WIDTH,
    STRIP_HEIGHT,
    FREE_LABEL,
    LEGEND_ENTRIES,
    LEGEND_ROWS,
    legend_fill_colors,
    legend_strip_colors,
    MISSING_LABEL,
    UNSTORED_LABEL,
    UNUSED_LABEL,
    DiskSegment,
    BLOCK_SIZE,
    block_geometries,
    layout_segments,
    marker_pixel_in_segments,
    segment_color,
    segment_label_lines,
    segment_strip_color,
    legend_tooltip,
    segment_tooltip,
)


TEXT_PADDING = 3
SELECTION_PEN_WIDTH = 3
WARNING_PEN_WIDTH = 2
# Spec 029: dashed outline of the former area of a selected remnant.
DELETED_PEN_WIDTH = 2


def widget_colors(widget: QWidget) -> GraphicColors:
    """Colour set for the current palette of ``widget`` (Spec 041).

    Read while painting, so a theme change needs no further code.
    """
    return graphic_colors(is_dark(widget.palette()))


def _paint_hatch(painter: QPainter, rect: QRect, colors: GraphicColors) -> None:
    painter.fillRect(rect, QBrush(QColor(colors.free_hatch), Qt.BrushStyle.BDiagPattern))


def _paint_missing_hatch(painter: QPainter, rect: QRect, colors: GraphicColors) -> None:
    """Red hatch of areas that exist in the tables but in no file (Spec 012)."""
    painter.fillRect(rect, QBrush(QColor(colors.missing_hatch), Qt.BrushStyle.BDiagPattern))


def _paint_unstored_hatch(painter: QPainter, rect: QRect, colors: GraphicColors) -> None:
    """Grey hatch, opposite direction to "free", of areas that are not stored (Spec 013)."""
    painter.fillRect(rect, QBrush(QColor(colors.unstored_hatch), Qt.BrushStyle.FDiagPattern))


def _paint_unused_hatch(painter: QPainter, rect: QRect, colors: GraphicColors) -> None:
    """Grey cross hatch of file parts behind the drive map area (Spec 015)."""
    painter.fillRect(rect, QBrush(QColor(colors.unused_hatch), Qt.BrushStyle.DiagCrossPattern))


# The legend picks the hatch by label, not by colour.
LEGEND_HATCHES = {
    FREE_LABEL: _paint_hatch,
    UNSTORED_LABEL: _paint_unstored_hatch,
    UNUSED_LABEL: _paint_unused_hatch,
    MISSING_LABEL: _paint_missing_hatch,
}


def _overlay_x(rect: QRect, segment: DiskSegment, block: int) -> int:
    fraction = (block - segment.start_blocks) / segment.size_blocks
    return rect.left() + round(fraction * rect.width())


class PartitionBarWidget(QWidget):
    """Draws the partition and unallocated segments of one disk.

    Positioned by its parent placeholder via ``setGeometry`` only and reports no
    minimum width, so it never enlarges the disk row or the window.
    """

    segment_clicked = Signal(object)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, False)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._segments: tuple[DiskSegment, ...] = ()
        self._total_blocks = 0
        self._file_size_bytes = 0
        self._geometries: list[tuple[int, int]] = []
        self._blocks: list[tuple[int, int]] = []
        self._selected_key: tuple | None = None
        self._deleted_range: tuple[int, int] | None = None

    # --- data -----------------------------------------------------------
    def set_segments(
        self,
        segments: Sequence[DiskSegment],
        total_blocks: int,
        file_size_bytes: int | None = None,
    ) -> None:
        self._segments = tuple(segments)
        self._total_blocks = max(0, total_blocks)
        self._file_size_bytes = (
            self._total_blocks * BLOCK_SIZE if file_size_bytes is None else max(0, file_size_bytes)
        )
        if self._selected_key not in self.segment_keys():
            self._selected_key = None
        self._update_geometries()

    @property
    def segments(self) -> tuple[DiskSegment, ...]:
        return self._segments

    def segment_keys(self) -> list[tuple]:
        return [segment.key for segment in self._segments]

    def segment_geometries(self) -> list[tuple[int, int]]:
        """Gap-free slots of the segments, filling the bar."""
        return list(self._geometries)

    def block_geometries(self) -> list[tuple[int, int]]:
        """Drawn blocks: the slots minus the gaps between them (Spec 020)."""
        return list(self._blocks)

    def segment_rect(self, index: int) -> QRect:
        x, width = self._blocks[index]
        return QRect(x, 0, width, self.height())

    def segment_at(self, x: int) -> DiskSegment | None:
        """Segment whose drawn block holds ``x``; ``None`` on a gap (Spec 020)."""
        for segment, (position, width) in zip(self._segments, self._blocks, strict=True):
            if position <= x < position + width:
                return segment
        return None

    def marker_pixel(self, relative_position: float | None, width: int) -> int | None:
        """Marker pixel relative to the block holding its position (FR-008)."""
        if relative_position is None or not self._segments:
            return None
        position_blocks = relative_position * self._file_size_bytes / BLOCK_SIZE
        geometries = block_geometries(self._slots(width))
        return marker_pixel_in_segments(position_blocks, self._segments, geometries)

    # --- remnant outline (Spec 029) ---------------------------------------

    @property
    def deleted_range(self) -> tuple[int, int] | None:
        return self._deleted_range

    def set_deleted_range(self, deleted_range: tuple[int, int] | None) -> None:
        """Local ``(start, end)`` blocks (end exclusive) of a selected remnant, or ``None``."""
        if deleted_range != self._deleted_range:
            self._deleted_range = deleted_range
            self.update()

    def deleted_outline_rect(self) -> QRect | None:
        """Drawn outline: from the start block in the first covered block to
        the end block in the last one, across the gaps (research R5)."""
        if self._deleted_range is None:
            return None
        start, end = self._deleted_range
        left = right = None
        for segment, (x, width) in zip(self._segments, self._blocks, strict=True):
            seg_start = segment.start_blocks
            seg_end = seg_start + segment.size_blocks
            if width <= 0 or segment.size_blocks <= 0 or seg_end <= start or seg_start >= end:
                continue
            rect = QRect(x, 0, width, self.height())
            if left is None:
                left = _overlay_x(rect, segment, max(start, seg_start))
            right = _overlay_x(rect, segment, min(end, seg_end))
        if left is None or right is None:
            return None
        return QRect(left, 1, max(1, right - left), max(1, self.height() - 2))

    # --- selection ------------------------------------------------------
    @property
    def selected_key(self) -> tuple | None:
        return self._selected_key

    def set_selected_key(self, key: tuple | None) -> None:
        if key is not None and key not in self.segment_keys():
            key = None
        if key != self._selected_key:
            self._selected_key = key
            self.update()

    # --- Qt -------------------------------------------------------------
    def sizeHint(self) -> QSize:
        return QSize(0, 0)

    def minimumSizeHint(self) -> QSize:
        return QSize(0, 0)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._update_geometries()

    def _slots(self, width: int) -> list[tuple[int, int]]:
        # The slot minimum leaves room for the gap, so a drawn block keeps
        # the minimum width of Spec 010.
        return layout_segments(
            self._segments, self._total_blocks, width, min_width=MIN_BLOCK_WIDTH + BLOCK_GAP
        )

    def _update_geometries(self) -> None:
        self._geometries = self._slots(self.width())
        self._blocks = block_geometries(self._geometries)
        self.update()

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            segment = self.segment_at(int(event.position().x()))
            if segment is not None:
                self.segment_clicked.emit(segment.key)
                event.accept()
                return
        super().mousePressEvent(event)

    def event(self, event) -> bool:
        if event.type() == QEvent.Type.ToolTip:
            segment = self.segment_at(event.pos().x())
            if segment is None:
                QToolTip.hideText()
                event.ignore()
            else:
                QToolTip.showText(event.globalPos(), segment_tooltip(segment), self)
            return True
        return super().event(event)

    def paintEvent(self, event) -> None:
        if not self._segments:
            return
        painter = QPainter(self)
        try:
            colors = widget_colors(self)
            metrics = QFontMetrics(self.font())
            highlight = self.palette().color(QPalette.ColorRole.Highlight)
            for segment, (x, width) in zip(self._segments, self._blocks, strict=True):
                if width <= 0:
                    continue
                rect = QRect(x, 0, width, self.height())
                self._paint_segment(painter, metrics, segment, rect, highlight, colors)
            outline = self.deleted_outline_rect()
            if outline is not None:
                painter.setClipping(False)
                painter.setBrush(Qt.BrushStyle.NoBrush)
                pen = QPen(QColor(colors.deleted_outline), DELETED_PEN_WIDTH, Qt.PenStyle.DashLine)
                painter.setPen(pen)
                painter.drawRect(outline.adjusted(1, 0, -1, -1))
        finally:
            painter.end()

    def _paint_segment(
        self,
        painter: QPainter,
        metrics: QFontMetrics,
        segment: DiskSegment,
        rect: QRect,
        highlight: QColor,
        colors: GraphicColors,
    ) -> None:
        painter.setClipping(False)
        # Spec 020: coloured strip on top, plain body below; fill and hatch
        # of special areas and partial overlays stay inside the body.
        strip_height = min(STRIP_HEIGHT, rect.height())
        strip = QRect(rect.left(), rect.top(), rect.width(), strip_height)
        body = QRect(rect.left(), rect.top() + strip_height, rect.width(), rect.height() - strip_height)
        painter.fillRect(strip, QColor(segment_strip_color(segment, colors)))
        is_area = segment.is_free or segment.is_missing or segment.is_unstored or segment.is_unused
        painter.fillRect(body, QColor(segment_color(segment, colors) if is_area else colors.partition_body))
        if segment.is_free:
            _paint_hatch(painter, body, colors)
        elif segment.is_missing:
            _paint_missing_hatch(painter, body, colors)
        elif segment.is_unstored:
            _paint_unstored_hatch(painter, body, colors)
        elif segment.is_unused:
            _paint_unused_hatch(painter, body, colors)
        elif segment.size_blocks > 0:
            # Partition part reaching behind the file end: grey overlay for
            # the part that is not stored, red for the part not present,
            # each from its proportional position inside the block.
            right = rect.right() + 1
            # The overlays only have blocks if their start is set.
            if segment.missing_from_blocks is not None and segment.missing_blocks > 0:
                missing_x = _overlay_x(rect, segment, segment.missing_from_blocks)
            else:
                missing_x = right
            if segment.unstored_from_blocks is not None and segment.unstored_blocks > 0:
                unstored_x = _overlay_x(rect, segment, segment.unstored_from_blocks)
                _paint_unstored_hatch(painter, QRect(unstored_x, body.top(), missing_x - unstored_x, body.height()), colors)
            else:
                unstored_x = missing_x
            if segment.unused_from_blocks is not None and segment.unused_blocks > 0:
                # Spec 015: cross hatch behind the drive map end, up to the
                # grey or red overlay behind the file end.
                unused_x = _overlay_x(rect, segment, segment.unused_from_blocks)
                _paint_unused_hatch(painter, QRect(unused_x, body.top(), unstored_x - unused_x, body.height()), colors)
            if segment.missing_blocks > 0:
                _paint_missing_hatch(painter, QRect(missing_x, body.top(), right - missing_x, body.height()), colors)

        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(QColor(colors.block_border), 1))
        painter.drawRect(rect.adjusted(0, 0, -1, -1))

        if segment.truncated:
            pen = QPen(QColor(colors.truncated_border), WARNING_PEN_WIDTH, Qt.PenStyle.DashLine)
            painter.setPen(pen)
            painter.drawRect(rect.adjusted(1, 1, -1, -1))

        if segment.key == self._selected_key:
            painter.fillRect(rect, QBrush(highlight, Qt.BrushStyle.Dense6Pattern))
            pen = QPen(highlight, SELECTION_PEN_WIDTH)
            pen.setJoinStyle(Qt.PenJoinStyle.MiterJoin)
            painter.setPen(pen)
            painter.drawRect(rect.adjusted(1, 1, -2, -2))

        text_rect = body.adjusted(TEXT_PADDING + 1, TEXT_PADDING, -TEXT_PADDING - 1, -TEXT_PADDING)
        if text_rect.width() <= 0 or text_rect.height() <= 0:
            return
        painter.setClipRect(text_rect)
        painter.setPen(QColor(colors.text))
        line_height = metrics.height()
        y = text_rect.top()
        for line in segment_label_lines(segment):
            if line:
                text = metrics.elidedText(line, Qt.TextElideMode.ElideRight, text_rect.width())
                painter.drawText(
                    QRect(text_rect.left(), y, text_rect.width(), line_height),
                    int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter),
                    text,
                )
            y += line_height
        painter.setClipping(False)


class PartitionLegendWidget(QWidget):
    """Non-interactive colour legend for all partition types (FR-021).

    Painted directly (no child widgets) in two rows (Spec 016: partition
    types, special areas) and reporting no minimum width, so it never keeps
    the main window from shrinking. Each entry shows a tooltip; clicks do
    nothing and the legend never takes focus.
    """

    SWATCH_SIZE = 12
    SWATCH_STRIP_HEIGHT = 4
    ENTRY_SPACING = 16
    SWATCH_TEXT_SPACING = 5
    MARGIN = 12
    VERTICAL_MARGIN = 6
    ROW_SPACING = 2

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)

    def entries(self) -> tuple[tuple[str, str], ...]:
        return LEGEND_ENTRIES

    def rows(self) -> tuple[tuple[tuple[str, str], ...], ...]:
        return LEGEND_ROWS

    def _row_height(self) -> int:
        return max(self.SWATCH_SIZE, QFontMetrics(self.font()).height())

    def _height(self) -> int:
        rows = len(LEGEND_ROWS)
        return rows * self._row_height() + (rows - 1) * self.ROW_SPACING + 2 * self.VERTICAL_MARGIN

    def _entry_width(self, metrics: QFontMetrics, label: str) -> int:
        return self.SWATCH_SIZE + self.SWATCH_TEXT_SPACING + metrics.horizontalAdvance(label)

    def entry_rects(self) -> list[tuple[str, QRect]]:
        """Hit rectangle of each entry: swatch and label over the row height."""
        metrics = QFontMetrics(self.font())
        row_height = self._row_height()
        rects: list[tuple[str, QRect]] = []
        for row_index, row in enumerate(LEGEND_ROWS):
            y = self.VERTICAL_MARGIN + row_index * (row_height + self.ROW_SPACING)
            x = self.MARGIN
            for label, _ in row:
                width = self._entry_width(metrics, label)
                rects.append((label, QRect(x, y, width, row_height)))
                x += width + self.ENTRY_SPACING
        return rects

    def entry_at(self, pos: QPoint) -> str | None:
        for label, rect in self.entry_rects():
            if rect.contains(pos):
                return label
        return None

    def sizeHint(self) -> QSize:
        metrics = QFontMetrics(self.font())
        widest = max(
            sum(self._entry_width(metrics, label) for label, _ in row)
            + (len(row) - 1) * self.ENTRY_SPACING
            for row in LEGEND_ROWS
        )
        return QSize(widest + 2 * self.MARGIN, self._height())

    def minimumSizeHint(self) -> QSize:
        return QSize(0, self._height())

    def event(self, event) -> bool:
        if event.type() == QEvent.Type.ToolTip:
            label = self.entry_at(event.pos())
            if label is None:
                QToolTip.hideText()
                event.ignore()
            else:
                QToolTip.showText(event.globalPos(), legend_tooltip(label), self)
            return True
        return super().event(event)

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        try:
            colors = widget_colors(self)
            fills = legend_fill_colors(colors)
            strips = legend_strip_colors(colors)
            text_color = self.palette().color(QPalette.ColorRole.WindowText)
            for label, rect in self.entry_rects():
                center_y = rect.center().y()
                swatch = QRect(
                    rect.left(), center_y - self.SWATCH_SIZE // 2, self.SWATCH_SIZE, self.SWATCH_SIZE
                )
                painter.fillRect(swatch, QColor(fills[label]))
                hatch = LEGEND_HATCHES.get(label)
                if hatch is not None:
                    hatch(painter, swatch, colors)
                strip_color = strips.get(label)
                if strip_color is not None:
                    # Spec 020: special areas show their strip colour on top.
                    painter.fillRect(
                        QRect(swatch.left(), swatch.top(), swatch.width(), self.SWATCH_STRIP_HEIGHT),
                        QColor(strip_color),
                    )
                painter.setPen(QColor(colors.block_border))
                painter.drawRect(swatch.adjusted(0, 0, -1, -1))
                text_left = swatch.right() + 1 + self.SWATCH_TEXT_SPACING
                painter.setPen(text_color)
                painter.drawText(
                    QRect(text_left, rect.top(), rect.right() - text_left + 3, rect.height()),
                    int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter),
                    label,
                )
        finally:
            painter.end()
