from __future__ import annotations

from collections import Counter

from itertools import pairwise
import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QEvent, QPoint, Qt
from PySide6.QtGui import QColor, QHelpEvent, QPalette
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QToolTip

from cmd_partitionscout.disk_layout import calculate_marker_pixel
from cmd_partitionscout.disk_model import CmdHdMarker
from cmd_partitionscout.disk_view import DiskPlaceholderWidget
from cmd_partitionscout.graphic_colors import DARK, LIGHT
from cmd_partitionscout.partition_bar import PartitionBarWidget, PartitionLegendWidget
from cmd_partitionscout.partition_layout import (
    BLOCK_GAP,
    STRIP_HEIGHT,
    LEGEND_ENTRIES,
    PARTITION_TYPE_COLORS,
    build_segments,
    total_blocks_for_size,
)
from test_partition_layout import (
    DRIVE56,
    DRIVE56_SIZE,
    EMPTY_X64SC,
    EMPTY_X64SC_SIZE,
)


def app() -> QApplication:
    return QApplication.instance() or QApplication([])


def make_placeholder(partitions, file_size, width=800, height=72, marker_position=None):
    app()
    placeholder = DiskPlaceholderWidget(
        None,
        CmdHdMarker(relative_position=marker_position),
        build_segments(partitions, file_size),
        total_blocks_for_size(file_size),
    )
    placeholder.resize(width, height)
    placeholder.show()
    app().processEvents()
    return placeholder


def bottom_center_color(bar: PartitionBarWidget, index: int) -> QColor:
    image = bar.grab().toImage()
    rect = bar.segment_rect(index)
    # Below the three text lines, away from borders.
    return image.pixelColor(rect.center().x(), rect.bottom() - 6)


def test_bar_fills_placeholder_with_one_block_per_segment() -> None:
    placeholder = make_placeholder(DRIVE56, DRIVE56_SIZE)
    bar = placeholder.partition_bar

    assert bar.geometry() == placeholder.rect()
    geometries = bar.segment_geometries()
    assert [segment.kind for segment in bar.segments] == ["free", "partition", "partition"]
    assert len(geometries) == 3
    assert sum(width for _, width in geometries) == bar.width()
    placeholder.close()


def test_bar_geometry_follows_resize() -> None:
    placeholder = make_placeholder(DRIVE56, DRIVE56_SIZE, width=800)
    bar = placeholder.partition_bar
    wide = bar.segment_geometries()

    placeholder.resize(400, 72)
    app().processEvents()
    narrow = bar.segment_geometries()

    assert sum(width for _, width in narrow) == 400
    assert narrow[2][1] < wide[2][1]
    # The large NATIVE block stays proportional (7664 of 8192 blocks).
    assert abs(narrow[2][1] - 400 * 7664 / 8192) <= 2
    placeholder.close()


def test_blocks_are_painted_in_type_colors() -> None:
    placeholder = make_placeholder(DRIVE56, DRIVE56_SIZE)
    bar = placeholder.partition_bar

    # Spec 020: type colour in the strip on top, white body below.
    image = bar.grab().toImage()
    rect = bar.segment_rect(2)
    assert image.pixelColor(rect.center().x(), STRIP_HEIGHT // 2) == QColor(PARTITION_TYPE_COLORS[0x01])
    assert bottom_center_color(bar, 2) == QColor(LIGHT.partition_body)
    # The free block is hatched: it contains its fill colour.
    rect = bar.segment_rect(0)
    colors = {
        image.pixelColor(x, y).name()
        for x in range(rect.left() + 2, rect.right() - 1)
        for y in range(rect.bottom() - 10, rect.bottom() - 2)
    }
    assert QColor(LIGHT.free_fill).name() in colors
    placeholder.close()


def test_truncated_partition_has_red_dashed_border() -> None:
    placeholder = make_placeholder(EMPTY_X64SC, EMPTY_X64SC_SIZE)
    bar = placeholder.partition_bar
    last = len(bar.segments) - 1
    assert bar.segments[last].truncated

    image = bar.grab().toImage()
    rect = bar.segment_rect(last)
    border = {image.pixelColor(x, rect.top() + 1).name() for x in range(rect.left(), rect.right())}
    assert QColor(LIGHT.truncated_border).name() in border
    placeholder.close()


def test_marker_stays_on_top_at_unchanged_position_and_lets_clicks_through() -> None:
    placeholder = make_placeholder(DRIVE56, DRIVE56_SIZE, marker_position=0.047237396240234375)
    bar = placeholder.partition_bar
    marker = placeholder.marker

    assert marker.isVisible()
    assert marker.x() == bar.marker_pixel(0.047237396240234375, placeholder.width())
    children = placeholder.children()
    assert children.index(marker) > children.index(bar)
    assert marker.testAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
    # The marker lies inside the system partition block.
    assert bar.segment_at(marker.x()).partition.partition_number == 0

    # A real click on the marker line is routed to the bar below it.
    assert placeholder.childAt(QPoint(marker.x(), 30)) is bar
    clicked = []
    bar.segment_clicked.connect(clicked.append)
    QTest.mouseClick(bar, Qt.MouseButton.LeftButton, pos=QPoint(marker.x(), 30))
    assert clicked == [("partition", DRIVE56[0].partition_id)]
    placeholder.close()


def test_click_emits_segment_key_and_selection_is_highlighted() -> None:
    placeholder = make_placeholder(DRIVE56, DRIVE56_SIZE)
    bar = placeholder.partition_bar
    clicked = []
    bar.segment_clicked.connect(clicked.append)

    QTest.mouseClick(bar, Qt.MouseButton.LeftButton, pos=bar.segment_rect(2).center())
    QTest.mouseClick(bar, Qt.MouseButton.LeftButton, pos=bar.segment_rect(0).center())
    assert clicked == [("partition", DRIVE56[1].partition_id), ("free", 0, 0)]

    before = bar.grab().toImage()
    bar.set_selected_key(("partition", DRIVE56[1].partition_id))
    after = bar.grab().toImage()
    rect = bar.segment_rect(2)
    highlight = bar.palette().color(QPalette.ColorRole.Highlight)
    assert after.pixelColor(rect.left() + 2, rect.center().y()) == highlight
    assert before.pixelColor(rect.left() + 2, rect.center().y()) != highlight

    bar.set_selected_key(("partition", 999))
    assert bar.selected_key is None
    placeholder.close()


def test_tooltip_shows_segment_details() -> None:
    placeholder = make_placeholder(DRIVE56, DRIVE56_SIZE)
    bar = placeholder.partition_bar
    position = bar.segment_rect(1).center()

    event = QHelpEvent(QEvent.Type.ToolTip, position, bar.mapToGlobal(position))
    QApplication.sendEvent(bar, event)

    assert "Start: 384 Blöcke" in QToolTip.text()
    assert "Größe: 144 Blöcke (72 KB)" in QToolTip.text()
    QToolTip.hideText()
    placeholder.close()


def test_legend_lists_all_ten_types_and_never_forces_width() -> None:
    app()
    legend = PartitionLegendWidget()

    assert legend.entries() == LEGEND_ENTRIES
    assert len(legend.entries()) == 13
    assert legend.minimumSizeHint().width() == 0
    assert legend.focusPolicy() == Qt.FocusPolicy.NoFocus
    legend.resize(200, legend.sizeHint().height())
    assert not legend.grab().isNull()
    legend.close()


EMPTY_X64SC_MARKER = 198128 / EMPTY_X64SC_SIZE


def test_marker_lies_in_system_block_despite_minimum_widths() -> None:
    # Proportionally the marker would be at ~4 px, inside the enlarged leading
    # free block; it must be drawn inside the system partition block instead.
    for width in (300, 727, 1200):
        placeholder = make_placeholder(
            EMPTY_X64SC, EMPTY_X64SC_SIZE, width=width, marker_position=EMPTY_X64SC_MARKER
        )
        bar = placeholder.partition_bar
        marker = placeholder.marker
        system_x, system_width = bar.segment_geometries()[1]

        assert marker.isVisible()
        assert system_x <= marker.x() <= system_x + system_width - 2
        assert bar.segment_at(marker.x()).partition.partition_number == 0
        if width <= 727:
            # Here the file-proportional pixel would miss the system block.
            assert calculate_marker_pixel(EMPTY_X64SC_MARKER, width) < system_x
        placeholder.close()


def test_marker_without_partitions_stays_file_proportional() -> None:
    placeholder = make_placeholder((), 0, width=800, marker_position=0.25)

    assert placeholder.partition_bar.marker_pixel(0.25, 800) is None
    assert placeholder.marker.x() == calculate_marker_pixel(0.25, 800)
    placeholder.close()


# --- Spec 011: readable tooltips --------------------------------------------


def visible_tooltip_label():
    labels = [
        widget
        for widget in QApplication.topLevelWidgets()
        if widget.metaObject().className() == "QTipLabel" and widget.isVisible()
    ]
    assert len(labels) == 1
    return labels[0]


def show_tooltip(bar: PartitionBarWidget, index: int):
    position = bar.segment_rect(index).center()
    QApplication.sendEvent(bar, QHelpEvent(QEvent.Type.ToolTip, position, bar.mapToGlobal(position)))
    app().processEvents()
    return visible_tooltip_label()


def relative_luminance(color: QColor) -> float:
    def channel(value: float) -> float:
        return value / 12.92 if value <= 0.03928 else ((value + 0.055) / 1.055) ** 2.4

    return 0.2126 * channel(color.redF()) + 0.7152 * channel(color.greenF()) + 0.0722 * channel(color.blueF())


def contrast_ratio(first: QColor, second: QColor) -> float:
    lighter, darker = sorted((relative_luminance(first), relative_luminance(second)), reverse=True)
    return (lighter + 0.05) / (darker + 0.05)


def pixel_counts(image) -> dict[int, int]:
    counts: dict[int, int] = {}
    for y in range(image.height()):
        for x in range(image.width()):
            rgb = image.pixel(x, y) & 0xFFFFFF
            counts[rgb] = counts.get(rgb, 0) + 1
    return counts


def assert_tooltip_readable(bar: PartitionBarWidget, index: int) -> None:
    palette = QApplication.palette()
    base = palette.color(QPalette.ColorRole.ToolTipBase)
    text = palette.color(QPalette.ColorRole.ToolTipText)
    label = show_tooltip(bar, index)
    counts = pixel_counts(label.grab().toImage())
    background_rgb = max(counts, key=counts.get)

    assert QColor(background_rgb) == QColor(base.rgb() & 0xFFFFFF)
    assert background_rgb != 0x000000
    assert counts.get(text.rgb() & 0xFFFFFF, 0) > 0
    assert contrast_ratio(QColor(background_rgb), text) >= 4.5
    QToolTip.hideText()
    app().processEvents()


def test_tooltip_uses_system_tooltip_colors() -> None:
    placeholder = make_placeholder(DRIVE56, DRIVE56_SIZE)
    bar = placeholder.partition_bar
    partition_index = next(i for i, s in enumerate(bar.segments) if not s.is_free)
    free_index = next(i for i, s in enumerate(bar.segments) if s.is_free)
    assert_tooltip_readable(bar, partition_index)
    assert_tooltip_readable(bar, free_index)
    placeholder.close()

    placeholder = make_placeholder(EMPTY_X64SC, EMPTY_X64SC_SIZE)
    bar = placeholder.partition_bar
    truncated_index = next(i for i, s in enumerate(bar.segments) if s.truncated)
    assert_tooltip_readable(bar, truncated_index)
    placeholder.close()


def test_disk_view_stylesheets_do_not_reach_tooltip() -> None:
    placeholder = make_placeholder(DRIVE56, DRIVE56_SIZE)

    # Spec 041: no style sheets at all, so none can reach the tooltip.
    assert placeholder.styleSheet() == ""
    assert placeholder.partition_bar.styleSheet() == ""
    placeholder.close()


def test_placeholder_keeps_grey_background_and_border() -> None:
    placeholder = make_placeholder((), 0, width=200, height=72)
    image = placeholder.grab().toImage()

    assert image.pixelColor(100, 36) == QColor("#d8d8d8")
    assert image.pixelColor(0, 36) == QColor("#888888")
    assert image.pixelColor(100, 0) == QColor("#888888")
    placeholder.close()


# --- Spec 012: missing areas, overlay and parts --------------------------------

def test_missing_area_overlay_and_part_label_are_drawn() -> None:
    from PySide6.QtGui import QColor

    from cmd_partitionscout.partition_layout import (
        DiskSegment,
        segment_label_lines,
        segment_tooltip,
    )

    app()
    partition = DRIVE56[1]
    part = DiskSegment(
        "partition", 0, 100, partition, True, disk_index=0, part_number=2, part_count=3,
        missing_from_blocks=50, disk_numbers=(0, 1, 2),
    )
    missing = DiskSegment("missing", 100, 100, disk_index=0)
    bar = PartitionBarWidget()
    bar.resize(400, 72)
    bar.set_segments((part, missing), 200, 50 * 512)
    bar.show()
    image = bar.grab().toImage()
    red = QColor(LIGHT.missing_hatch)

    def has_red(x0, x1):
        return any(
            image.pixelColor(x, y) == red
            for x in range(x0, x1) for y in range(5, 67)
        )

    assert not has_red(10, 90)       # present part of the partition
    assert has_red(110, 190)         # partition behind the file end
    assert has_red(210, 390)         # missing area
    assert segment_label_lines(part)[0].startswith("⚠ ")
    assert segment_label_lines(part)[2].endswith("(Teil 2/3)")
    tooltip = segment_tooltip(part)
    assert "Teil 2 von 3 – Datenträger 0, 1, 2" in tooltip
    assert "Nicht vorhanden ab Block 50 (50 Blöcke" in tooltip
    assert segment_label_lines(missing)[0] == "Nicht vorhanden"
    assert segment_tooltip(missing).startswith("Nicht vorhanden\nStart: 100 Blöcke")
    bar.close()


# --- Spec 013: "not stored" blocks ---------------------------------------------

def _unstored_bar(width: int = 400):
    from cmd_partitionscout.partition_layout import UNSTORED_KIND, DiskSegment, compress_unstored

    app()
    bar = PartitionBarWidget()
    segments = compress_unstored([
        DiskSegment("free", 0, 300, disk_index=0),
        DiskSegment(UNSTORED_KIND, 300, 9000, disk_index=0),
    ])
    bar.set_segments(segments, 400)
    bar.resize(width, 72)
    bar.show()
    app().processEvents()
    return bar


def test_unstored_block_takes_a_quarter_and_is_selectable_alone() -> None:
    bar = _unstored_bar()
    (_, free_width), (x, width) = bar.segment_geometries()

    assert abs(width - 100) <= 1
    clicked = []
    bar.segment_clicked.connect(clicked.append)
    QTest.mouseClick(bar, Qt.MouseButton.LeftButton, pos=QPoint(x + width // 2, 36))
    assert clicked == [("unstored", 0, 300)]
    bar.set_selected_key(clicked[0])
    assert bar.selected_key == ("unstored", 0, 300)
    assert not bar.grab().isNull()
    bar.close()


def test_unstored_block_tooltip_shows_the_real_size() -> None:
    bar = _unstored_bar()
    x, width = bar.segment_geometries()[1]
    position = QPoint(x + width // 2, 36)
    event = QHelpEvent(QEvent.Type.ToolTip, position, bar.mapToGlobal(position))
    QApplication.sendEvent(bar, event)

    text = QToolTip.text()
    assert "Nicht gespeichert" in text and "9000 Blöcke" in text and "verkürzt dargestellt" in text
    QToolTip.hideText()
    bar.close()


# --- Spec 015: "not used" blocks -----------------------------------------------

def _colors_in(image, x0: int, x1: int) -> set[str]:
    """Colours that cover at least 1 % of the columns ``x0`` to ``x1``.

    macOS smooths the labels through nearly every grey, so single pixels of a
    letter can have the colour of a hatch (Spec 042).
    """
    counts = Counter(image.pixelColor(x, y).name() for x in range(x0, x1) for y in range(5, 67))
    return {name for name, count in counts.items() if count * 100 >= (x1 - x0) * 62}


def test_unused_block_is_cross_hatched_grey_and_selectable_alone() -> None:
    from cmd_partitionscout.partition_layout import (
        UNSTORED_KIND,
        UNUSED_KIND,
        DiskSegment,
    )

    app()
    bar = PartitionBarWidget()
    segments = (
        DiskSegment("free", 0, 100, disk_index=0),
        DiskSegment(UNSTORED_KIND, 100, 100, disk_index=0),
        DiskSegment(UNUSED_KIND, 200, 100, disk_index=0),
    )
    bar.set_segments(segments, 300)
    bar.resize(300, 72)
    bar.show()
    app().processEvents()
    image = bar.grab().toImage()
    (_, _), (ux, uw), (nx, nw) = bar.segment_geometries()

    unused_colors = _colors_in(image, nx + 3, nx + nw - 3)
    assert QColor(LIGHT.unused_hatch).name() in unused_colors
    assert QColor(LIGHT.unstored_hatch).name() not in unused_colors
    assert QColor(LIGHT.unused_hatch).name() not in _colors_in(image, ux + 3, ux + uw - 3)
    assert QColor(LIGHT.truncated_border).name() not in unused_colors

    # Cross hatch: hatch pixels on both diagonals through one hatch pixel.
    hatch = QColor(LIGHT.unused_hatch)
    rising = falling = 0
    for x in range(nx + 10, nx + nw - 10):
        for y in range(10, 60):
            if image.pixelColor(x, y) == hatch:
                rising += image.pixelColor(x + 1, y - 1) == hatch
                falling += image.pixelColor(x + 1, y + 1) == hatch
    assert rising > 0 and falling > 0

    clicked = []
    bar.segment_clicked.connect(clicked.append)
    QTest.mouseClick(bar, Qt.MouseButton.LeftButton, pos=QPoint(nx + nw // 2, 36))
    assert clicked == [(UNUSED_KIND, 0, 200)]
    bar.close()


def test_partition_part_behind_drive_map_end_gets_cross_hatch_overlay() -> None:
    from cmd_partitionscout.partition_layout import DiskSegment

    app()
    partition = DRIVE56[1]
    part = DiskSegment("partition", 0, 100, partition, True, disk_index=0, unused_from_blocks=50)
    bar = PartitionBarWidget()
    bar.resize(200, 72)
    bar.set_segments((part,), 100)
    bar.show()
    app().processEvents()
    image = bar.grab().toImage()
    hatch = QColor(LIGHT.unused_hatch).name()

    assert hatch not in _colors_in(image, 10, 90)
    assert hatch in _colors_in(image, 110, 190)
    bar.close()


# --- Spec 016: two-row legend with tooltips -----------------------------------

def _old_single_row_width(legend: PartitionLegendWidget) -> int:
    from PySide6.QtGui import QFontMetrics

    metrics = QFontMetrics(legend.font())
    width = 2 * legend.MARGIN
    for label, _ in LEGEND_ENTRIES:
        width += legend.SWATCH_SIZE + legend.SWATCH_TEXT_SPACING
        width += metrics.horizontalAdvance(label) + legend.ENTRY_SPACING
    return width


def test_legend_draws_two_rows_and_is_narrower() -> None:
    app()
    legend = PartitionLegendWidget()
    legend.resize(1200, legend.sizeHint().height())

    rects = legend.entry_rects()
    assert len(rects) == 13
    first_row, second_row = rects[:9], rects[9:]
    assert [label for label, _ in rects] == [label for label, _ in LEGEND_ENTRIES]
    assert len({rect.top() for _, rect in first_row}) == 1
    assert len({rect.top() for _, rect in second_row}) == 1
    assert first_row[0][1].bottom() < second_row[0][1].top()
    for row in (first_row, second_row):
        for (_, left), (_, right) in pairwise(row):
            assert left.right() < right.left()
    assert legend.rows()[0] == LEGEND_ENTRIES[:9]

    row_height = first_row[0][1].height()
    assert legend.sizeHint().height() >= 2 * row_height
    assert legend.sizeHint().height() == legend.minimumSizeHint().height()
    assert legend.sizeHint().width() <= 0.65 * _old_single_row_width(legend)
    if sys.platform == "linux":   # an absolute width depends on the font of the system (Spec 040, 042)
        assert legend.sizeHint().width() <= 800
    assert legend.minimumSizeHint().width() == 0
    legend.close()


def test_narrow_legend_keeps_two_rows() -> None:
    app()
    legend = PartitionLegendWidget()
    legend.resize(200, legend.minimumSizeHint().height())

    assert legend.minimumSizeHint().width() == 0
    assert legend.height() == legend.sizeHint().height()
    assert not legend.grab().isNull()
    legend.close()


def test_legend_entry_at_hits_swatch_and_text_only() -> None:
    app()
    legend = PartitionLegendWidget()
    legend.resize(1200, legend.sizeHint().height())
    rects = legend.entry_rects()

    for label, rect in rects:
        swatch_point = QPoint(rect.left() + legend.SWATCH_SIZE // 2, rect.center().y())
        text_point = QPoint(rect.right() - 2, rect.center().y())
        assert legend.entry_at(swatch_point) == label
        assert legend.entry_at(text_point) == label

    (_, first), (_, second) = rects[0], rects[1]
    gap = QPoint((first.right() + second.left()) // 2, first.center().y())
    assert legend.entry_at(gap) is None
    assert legend.entry_at(QPoint(2, first.center().y())) is None
    last = rects[8][1]
    assert legend.entry_at(QPoint(last.right() + 10, last.center().y())) is None
    legend.close()


def test_legend_shows_tooltip_on_entries_only() -> None:
    from cmd_partitionscout.partition_layout import legend_tooltip

    app()
    legend = PartitionLegendWidget()
    legend.resize(1200, legend.sizeHint().height())
    legend.show()
    assert not legend.testAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

    label, rect = legend.entry_rects()[10]
    event = QHelpEvent(QEvent.Type.ToolTip, rect.center(), legend.mapToGlobal(rect.center()))
    QApplication.sendEvent(legend, event)
    assert event.isAccepted()
    assert QToolTip.text() == legend_tooltip(label)
    QToolTip.hideText()

    outside = QPoint(2, rect.center().y())
    event = QHelpEvent(QEvent.Type.ToolTip, outside, legend.mapToGlobal(outside))
    QApplication.sendEvent(legend, event)
    assert not event.isAccepted()
    legend.close()


def test_legend_click_does_nothing_and_takes_no_focus() -> None:
    app()
    legend = PartitionLegendWidget()
    legend.resize(1200, legend.sizeHint().height())
    legend.show()

    _, rect = legend.entry_rects()[0]
    QTest.mouseClick(legend, Qt.MouseButton.LeftButton, pos=rect.center())

    assert legend.focusPolicy() == Qt.FocusPolicy.NoFocus
    assert not legend.hasFocus()
    legend.close()


# --- Spec 020: strip, body and gaps ------------------------------------------

def test_blocks_are_separated_by_gaps_that_select_nothing() -> None:
    placeholder = make_placeholder(DRIVE56, DRIVE56_SIZE)
    bar = placeholder.partition_bar
    blocks = bar.block_geometries()
    slots = bar.segment_geometries()

    assert sum(width for _, width in slots) == bar.width()
    for (x, width), (next_x, _) in pairwise(blocks):
        assert next_x - (x + width) == BLOCK_GAP
    assert blocks[-1][0] + blocks[-1][1] == bar.width()

    # The gap shows the white row colour.
    image = placeholder.grab().toImage()
    gap_x = blocks[1][0] + blocks[1][1]
    assert image.pixelColor(gap_x, 40) == QColor("#ffffff")

    clicked = []
    bar.segment_clicked.connect(clicked.append)
    bar.set_selected_key(("partition", DRIVE56[1].partition_id))
    QTest.mouseClick(bar, Qt.MouseButton.LeftButton, pos=QPoint(gap_x, 40))
    assert clicked == []
    assert bar.selected_key == ("partition", DRIVE56[1].partition_id)
    assert bar.segment_at(gap_x) is None

    QToolTip.hideText()
    position = QPoint(gap_x, 40)
    QApplication.sendEvent(bar, QHelpEvent(QEvent.Type.ToolTip, position, bar.mapToGlobal(position)))
    assert not QToolTip.isVisible()
    placeholder.close()


def test_special_areas_have_their_strip_colour_and_keep_the_hatch() -> None:
    from cmd_partitionscout.partition_layout import (
        MISSING_KIND,
        UNSTORED_KIND,
        UNUSED_KIND,
        DiskSegment,
    )

    app()
    bar = PartitionBarWidget()
    segments = (
        DiskSegment("free", 0, 100, disk_index=0),
        DiskSegment(UNSTORED_KIND, 100, 100, disk_index=0),
        DiskSegment(UNUSED_KIND, 200, 100, disk_index=0),
        DiskSegment(MISSING_KIND, 300, 100, disk_index=0),
    )
    bar.set_segments(segments, 400)
    bar.resize(400, 80)
    bar.show()
    app().processEvents()
    image = bar.grab().toImage()

    expected = (LIGHT.free_strip, LIGHT.unstored_strip, LIGHT.unused_strip, LIGHT.missing_strip)
    for index, strip in enumerate(expected):
        rect = bar.segment_rect(index)
        assert image.pixelColor(rect.center().x(), STRIP_HEIGHT // 2) == QColor(strip)
    assert QColor(LIGHT.free_hatch).name() in _colors_in(image, 3, 90)
    rect = bar.segment_rect(3)
    body = {
        image.pixelColor(x, y).name()
        for x in range(rect.left() + 3, rect.right() - 2)
        for y in range(STRIP_HEIGHT + 2, 75)
    }
    assert QColor(LIGHT.missing_hatch).name() in body
    bar.close()


def test_partial_overlay_stays_out_of_the_strip() -> None:
    from cmd_partitionscout.partition_layout import DiskSegment

    app()
    partition = DRIVE56[1]
    part = DiskSegment("partition", 0, 100, partition, True, disk_index=0, missing_from_blocks=50)
    bar = PartitionBarWidget()
    bar.resize(200, 80)
    bar.set_segments((part,), 100, 50 * 512)
    bar.show()
    app().processEvents()
    image = bar.grab().toImage()

    # Below the red dashed warning frame of the truncated partition.
    strip = {image.pixelColor(x, y).name() for x in range(110, 190) for y in range(4, STRIP_HEIGHT)}
    assert strip == {QColor(PARTITION_TYPE_COLORS[0x01]).name()}
    assert QColor(LIGHT.missing_hatch).name() in {
        image.pixelColor(x, y).name() for x in range(110, 190) for y in range(STRIP_HEIGHT, 75)
    }
    bar.close()


def test_marker_is_never_drawn_in_a_gap() -> None:
    for width in (300, 727, 1200):
        placeholder = make_placeholder(
            EMPTY_X64SC, EMPTY_X64SC_SIZE, width=width, marker_position=EMPTY_X64SC_MARKER
        )
        bar = placeholder.partition_bar
        x = placeholder.marker.x()
        assert bar.segment_at(x) is not None
        assert bar.segment_at(x + 1) is not None
        assert placeholder.marker.height() == placeholder.height()
        placeholder.close()


def test_legend_swatches_of_special_areas_show_the_strip_colour() -> None:
    from cmd_partitionscout.partition_layout import legend_strip_colors

    app()
    legend = PartitionLegendWidget()
    legend.resize(1200, legend.sizeHint().height())
    image = legend.grab().toImage()
    rects = dict(legend.entry_rects())

    for label, color in legend_strip_colors().items():
        rect = rects[label]
        top = rect.center().y() - legend.SWATCH_SIZE // 2
        assert image.pixelColor(rect.left() + legend.SWATCH_SIZE // 2, top + 2) == QColor(color)
    native = rects["Native"]
    assert image.pixelColor(native.left() + 6, native.center().y()) == QColor(PARTITION_TYPE_COLORS[0x01])
    legend.close()


# --- Spec 029: outline of the former area of a remnant ------------------------

from test_partition_layout import make_partition  # noqa: E402


def _bar_with_three_blocks(width: int = 800) -> PartitionBarWidget:
    app()
    segments = build_segments([make_partition(1, 1, 0, 100), make_partition(2, 2, 200, 100)], 300 * 512)
    bar = PartitionBarWidget()
    bar.set_segments(segments, 300)
    bar.resize(width, 60)
    bar.show()
    app().processEvents()
    return bar


def _x(bar: PartitionBarWidget, index: int, block: int) -> int:
    segment = bar.segments[index]
    x, width = bar.block_geometries()[index]
    return x + round((block - segment.start_blocks) / segment.size_blocks * width)


def test_outline_spans_several_blocks_and_the_gaps_between() -> None:
    """T022: from x(start) in the first to x(end) in the last covered segment."""
    bar = _bar_with_three_blocks()
    assert bar.deleted_outline_rect() is None
    bar.set_deleted_range((50, 250))
    assert bar.deleted_range == (50, 250)
    rect = bar.deleted_outline_rect()
    assert rect.left() == _x(bar, 0, 50)
    assert rect.left() + rect.width() == _x(bar, 2, 250)
    assert rect.top() >= 0 and rect.bottom() < bar.height()


def test_outline_inside_one_block_is_proportional() -> None:
    bar = _bar_with_three_blocks()
    bar.set_deleted_range((120, 180))
    rect = bar.deleted_outline_rect()
    assert (rect.left(), rect.left() + rect.width()) == (_x(bar, 1, 120), _x(bar, 1, 180))
    bar.set_deleted_range((0, 100))
    rect = bar.deleted_outline_rect()
    x, width = bar.block_geometries()[0]
    assert (rect.left(), rect.left() + rect.width()) == (x, x + width)


def test_outline_without_overlap_or_range_is_none() -> None:
    bar = _bar_with_three_blocks()
    bar.set_deleted_range((400, 500))
    assert bar.deleted_outline_rect() is None
    bar.set_deleted_range(None)
    assert bar.deleted_outline_rect() is None


def test_outline_over_a_shortened_block(monkeypatch) -> None:
    """T022: shortened segments (``display_blocks``) are mapped proportionally."""
    from cmd_partitionscout.partition_layout import UNSTORED_KIND, DiskSegment

    app()
    segments = (DiskSegment("partition", 0, 100, make_partition(1, 1, 0, 100)),
                DiskSegment(UNSTORED_KIND, 100, 9900, display_blocks=50.0))
    bar = PartitionBarWidget()
    bar.set_segments(segments, 150)
    bar.resize(600, 60)
    bar.set_deleted_range((50, 5050))
    rect = bar.deleted_outline_rect()
    assert rect.left() == _x(bar, 0, 50)
    assert rect.left() + rect.width() == _x(bar, 1, 5050)


def test_outline_is_painted_and_keeps_clicks_and_tooltips() -> None:
    """T022: drawing in the outline colour; click and tooltip as without outline."""
    bar = _bar_with_three_blocks()
    image_before = bar.grab().toImage()
    bar.set_deleted_range((120, 180))
    image = bar.grab().toImage()
    rect = bar.deleted_outline_rect()
    column = rect.left() + rect.width() // 2
    colours = {QColor(image.pixel(column, y)).name() for y in range(bar.height())}
    assert QColor(LIGHT.deleted_outline).name() in colours
    assert QColor(LIGHT.deleted_outline).name() not in {
        QColor(image_before.pixel(column, y)).name() for y in range(bar.height())}
    clicked = []
    bar.segment_clicked.connect(clicked.append)
    x, width = bar.block_geometries()[2]
    QTest.mouseClick(bar, Qt.MouseButton.LeftButton, pos=QPoint(x + width // 2, 30))
    assert clicked == [bar.segments[2].key]
    assert bar.deleted_range == (120, 180)


# --- Spec 041: dark theme -------------------------------------------------------

from theme_helpers import DARK_HIGHLIGHT, dark_theme, has_text_color  # noqa: E402


def _drawn_bar(segments, total_blocks: int, width: int) -> PartitionBarWidget:
    app()
    bar = PartitionBarWidget()
    bar.set_segments(segments, total_blocks)
    bar.resize(width, 80)
    bar.show()
    app().processEvents()
    return bar


def _colors_of(image, x0: int, x1: int, y0: int, y1: int) -> set[str]:
    return {image.pixelColor(x, y).name() for x in range(x0, x1) for y in range(y0, y1)}


def _body_colors(image, rect) -> set[str]:
    return _colors_of(image, rect.left() + 3, rect.right() - 2, STRIP_HEIGHT + 2, rect.bottom() - 2)


def test_type_strips_keep_their_colour_on_a_dark_body() -> None:
    types = list(PARTITION_TYPE_COLORS)
    segments = build_segments(
        [make_partition(i + 1, i, i * 100, 100, type_) for i, type_ in enumerate(types)],
        len(types) * 100 * 512,
    )
    with dark_theme():
        bar = _drawn_bar(segments, len(types) * 100, 900)
        image = bar.grab().toImage()
        for index, type_ in enumerate(types):
            rect = bar.segment_rect(index)
            strip = image.pixelColor(rect.center().x(), STRIP_HEIGHT // 2)
            assert strip == QColor(PARTITION_TYPE_COLORS[type_])
            assert image.pixelColor(rect.center().x(), rect.bottom() - 3) == QColor(DARK.partition_body)
        bar.close()


def test_special_areas_and_legend_share_the_dark_colours() -> None:
    from cmd_partitionscout.partition_layout import DiskSegment

    areas = {
        "free": ("Nicht zugeordnet", DARK.free_fill, DARK.free_hatch, DARK.free_strip),
        "unstored": ("Nicht gespeichert", DARK.unstored_fill, DARK.unstored_hatch, DARK.unstored_strip),
        "unused": ("Nicht genutzt", DARK.unused_fill, DARK.unused_hatch, DARK.unused_strip),
        "missing": ("Nicht vorhanden", DARK.missing_fill, DARK.missing_hatch, DARK.missing_strip),
    }
    with dark_theme():
        bar = _drawn_bar([DiskSegment(kind, i * 100, 100) for i, kind in enumerate(areas)], 400, 600)
        legend = PartitionLegendWidget()
        legend.resize(1200, legend.sizeHint().height())
        image, legend_image = bar.grab().toImage(), legend.grab().toImage()
        rects = dict(legend.entry_rects())
        for index, (label, fill, hatch, strip) in enumerate(areas.values()):
            rect = bar.segment_rect(index)
            assert image.pixelColor(rect.center().x(), STRIP_HEIGHT // 2) == QColor(strip)
            body = _body_colors(image, rect)
            assert {fill, hatch} <= body and has_text_color(body, DARK.text)
            entry = rects[label]
            top = entry.center().y() - legend.SWATCH_SIZE // 2
            left, right = entry.left() + 1, entry.left() + legend.SWATCH_SIZE - 1
            assert legend_image.pixelColor(left + 4, top + 2) == QColor(strip)
            swatch = _colors_of(legend_image, left, right, top + legend.SWATCH_STRIP_HEIGHT,
                                top + legend.SWATCH_SIZE - 1)
            assert swatch == {fill, hatch}
            text = _colors_of(legend_image, right + 4, entry.right(), entry.top(), entry.bottom())
            assert has_text_color(text, "#f0f0f0")
        bar.close()
        legend.close()


def test_overlays_and_outlines_are_drawn_in_dark_colours() -> None:
    from cmd_partitionscout.partition_layout import DiskSegment

    part = DiskSegment("partition", 0, 400, DRIVE56[1], True, unused_from_blocks=100,
                       unstored_from_blocks=200, missing_from_blocks=300)
    with dark_theme():
        bar = _drawn_bar((part, DiskSegment("free", 400, 100)), 500, 502)
        image = bar.grab().toImage()
        for x, hatch in ((110, DARK.unused_hatch), (210, DARK.unstored_hatch), (310, DARK.missing_hatch)):
            # Below the three text lines.
            assert _colors_of(image, x, x + 80, 70, 76) == {DARK.partition_body, hatch}
        assert DARK.truncated_border in _colors_of(image, 0, 400, 1, 2)

        bar.set_deleted_range((100, 300))
        assert DARK.deleted_outline in _body_colors(bar.grab().toImage(), bar.segment_rect(0))
        bar.set_deleted_range(None)

        bar.set_selected_key(part.key)
        selected = bar.grab().toImage()
        assert selected.pixelColor(1, 40) == QColor(DARK_HIGHLIGHT)
        assert DARK_HIGHLIGHT in _colors_of(selected, 20, 80, 60, 74)
        bar.close()
