from __future__ import annotations

from itertools import pairwise
import pytest

from cmd_partitionscout.partition_layout import (
    FREE_COLOR,
    MISSING_COLOR,
    LEGEND_ENTRIES,
    UNSTORED_COLOR,
    UNSTORED_KIND,
    UNUSED_COLOR,
    UNUSED_KIND,
    compress_unstored,
    segments_display_blocks,
    MIN_BLOCK_WIDTH,
    PARTITION_TYPE_COLORS,
    UNKNOWN_TYPE_COLOR,
    DiskSegment,
    build_segments,
    layout_segments,
    marker_pixel_in_segments,
    segment_color,
    segment_label_lines,
    segment_tooltip,
    total_blocks_for_size,
)
from cmd_partitionscout.partition_model import PartitionEntry


def make_partition(
    partition_id: int,
    number: int,
    start: int,
    size: int,
    partition_type: int = 0x01,
    type_name: str = "Native",
    name: str | None = None,
    beyond_end: bool = False,
) -> PartitionEntry:
    return PartitionEntry(
        partition_id=partition_id,
        order=partition_id - 1,
        partition_number=number,
        is_system_partition=partition_type == 0xFF,
        partition_type=partition_type,
        partition_type_name=type_name,
        partition_name=name if name is not None else f"P{number}",
        start_scsi_blocks=start,
        size_scsi_blocks=size,
        raw_data=b"\x00" * 32,
        extends_beyond_file_end=beyond_end,
    )


DRIVE56_SIZE = 8192 * 512
DRIVE56 = (
    make_partition(1, 0, 384, 144, 0xFF, "Systempartition", "SYSTEM"),
    make_partition(2, 1, 528, 7664, 0x01, "Native", "NATIVE#01"),
)

EMPTY_X64SC_SIZE = 34094080
EMPTY_X64SC = (
    make_partition(1, 0, 384, 144, 0xFF, "Systempartition", "SYSTEM"),
    make_partition(2, 1, 528, 32640, name="65280"),
    make_partition(3, 2, 33168, 32640, name="2"),
    make_partition(4, 3, 65808, 1600, 0x04, "1581", "1581", beyond_end=True),
)


def describe(segments):
    return [
        (segment.kind, segment.start_blocks, segment.size_blocks, segment.truncated)
        for segment in segments
    ]


def assert_gap_free(geometries, bar_width):
    x = 0
    for position, width in geometries:
        assert position == x
        assert width >= 0
        x += width
    assert x == bar_width


def test_total_blocks_counts_partial_block() -> None:
    assert total_blocks_for_size(0) == 0
    assert total_blocks_for_size(512) == 1
    assert total_blocks_for_size(513) == 2


def test_drive56_segments_contain_leading_free_area_and_both_partitions() -> None:
    segments = build_segments(DRIVE56, DRIVE56_SIZE)

    assert describe(segments) == [
        ("free", 0, 384, False),
        ("partition", 384, 144, False),
        ("partition", 528, 7664, False),
    ]
    assert segments[1].partition is DRIVE56[0]
    assert segments[1].key == ("partition", 1)
    assert segments[0].key == ("free", 0, 0)


def test_empty_x64sc_last_partition_is_clipped_and_marked() -> None:
    total = total_blocks_for_size(EMPTY_X64SC_SIZE)
    segments = build_segments(EMPTY_X64SC, EMPTY_X64SC_SIZE)

    last = segments[-1]
    assert last.kind == "partition"
    assert last.partition.partition_number == 3
    assert last.truncated is True
    assert last.start_blocks + last.size_blocks == total
    assert [segment.kind for segment in segments] == ["free", "partition", "partition", "partition", "partition"]


def test_gaps_between_and_after_partitions_become_free_segments() -> None:
    partitions = (
        make_partition(1, 1, 100, 50),
        make_partition(2, 2, 200, 100),
    )
    segments = build_segments(partitions, 400 * 512)

    assert describe(segments) == [
        ("free", 0, 100, False),
        ("partition", 100, 50, False),
        ("free", 150, 50, False),
        ("partition", 200, 100, False),
        ("free", 300, 100, False),
    ]


def test_segments_follow_start_order_not_table_order() -> None:
    partitions = (
        make_partition(1, 1, 200, 100),
        make_partition(2, 2, 0, 200),
    )
    segments = build_segments(partitions, 300 * 512)

    assert [segment.partition.partition_number for segment in segments] == [2, 1]


def test_overlapping_partition_is_clamped_without_crash() -> None:
    partitions = (
        make_partition(1, 1, 0, 200),
        make_partition(2, 2, 100, 50),  # completely inside partition 1
        make_partition(3, 3, 150, 100),  # partly overlapping
    )
    segments = build_segments(partitions, 300 * 512)

    assert describe(segments) == [
        ("partition", 0, 200, False),
        ("partition", 200, 0, False),
        ("partition", 200, 50, False),
        ("free", 250, 50, False),
    ]
    assert len([segment for segment in segments if segment.kind == "partition"]) == 3


def test_partition_starting_behind_file_end_is_not_drawn() -> None:
    partitions = (
        make_partition(1, 1, 0, 100),
        make_partition(2, 2, 500, 100, beyond_end=True),
    )
    segments = build_segments(partitions, 200 * 512)

    assert describe(segments) == [
        ("partition", 0, 100, False),
        ("free", 100, 100, False),
    ]


def test_no_partitions_give_one_free_segment_and_empty_file_none() -> None:
    assert describe(build_segments((), 100 * 512)) == [("free", 0, 100, False)]
    assert build_segments(DRIVE56, 0) == ()


def test_layout_is_proportional_without_minimum_correction() -> None:
    segments = (
        DiskSegment("partition", 0, 250),
        DiskSegment("free", 250, 250),
        DiskSegment("partition", 500, 500),
    )
    geometries = layout_segments(segments, 1000, 400)

    assert geometries == [(0, 100), (100, 100), (200, 200)]
    assert_gap_free(geometries, 400)


def test_layout_matches_proportion_within_one_pixel() -> None:
    segments = build_segments(
        (make_partition(1, 1, 333, 333), make_partition(2, 2, 666, 334)),
        1000 * 512,
    )
    bar_width = 997
    geometries = layout_segments(segments, 1000, bar_width)

    assert_gap_free(geometries, bar_width)
    for segment, (x, width) in zip(segments, geometries, strict=True):
        assert abs(x - segment.start_blocks * bar_width / 1000) <= 1
        assert abs(width - segment.size_blocks * bar_width / 1000) <= 1


def test_small_segments_get_minimum_width_without_overlap() -> None:
    total = total_blocks_for_size(EMPTY_X64SC_SIZE)
    segments = build_segments(EMPTY_X64SC, EMPTY_X64SC_SIZE)
    bar_width = 700
    geometries = layout_segments(segments, total, bar_width)

    assert_gap_free(geometries, bar_width)
    assert all(width >= MIN_BLOCK_WIDTH for _, width in geometries)
    # The system partition (144 of 66592 blocks) would be < 2 px proportionally.
    system_width = geometries[1][1]
    assert system_width == MIN_BLOCK_WIDTH


def test_zero_sized_segment_still_gets_minimum_width() -> None:
    segments = (
        DiskSegment("partition", 0, 200),
        DiskSegment("partition", 200, 0),
        DiskSegment("partition", 200, 100),
    )
    geometries = layout_segments(segments, 300, 300)

    assert_gap_free(geometries, 300)
    assert geometries[1][1] == MIN_BLOCK_WIDTH


@pytest.mark.parametrize("bar_width", [0, 1, 5, 11, 17])
def test_too_narrow_bar_splits_evenly_and_never_overflows(bar_width) -> None:
    segments = build_segments(EMPTY_X64SC, EMPTY_X64SC_SIZE)
    geometries = layout_segments(segments, total_blocks_for_size(EMPTY_X64SC_SIZE), bar_width)

    assert len(geometries) == len(segments)
    assert_gap_free(geometries, bar_width)
    widths = [width for _, width in geometries]
    assert max(widths) - min(widths) <= 1


def test_layout_of_no_segments_is_empty() -> None:
    assert layout_segments((), 100, 500) == []


def test_colors_per_partition_type_and_free_area() -> None:
    segments = build_segments(EMPTY_X64SC, EMPTY_X64SC_SIZE)

    assert segment_color(segments[0]) == FREE_COLOR
    assert segment_color(segments[1]) == PARTITION_TYPE_COLORS[0xFF]
    assert segment_color(segments[2]) == PARTITION_TYPE_COLORS[0x01]
    assert segment_color(segments[-1]) == PARTITION_TYPE_COLORS[0x04]
    unknown = DiskSegment("partition", 0, 1, make_partition(9, 9, 0, 1, 0x42, "Unbekannt"))
    assert segment_color(unknown) == UNKNOWN_TYPE_COLOR


def test_type_colors_are_distinct_and_legend_has_thirteen_entries() -> None:
    colors = [color for _, color in LEGEND_ENTRIES]
    assert len(LEGEND_ENTRIES) == 13
    assert len(set(colors)) == 13
    assert LEGEND_ENTRIES[-4] == ("Nicht zugeordnet", FREE_COLOR)
    assert LEGEND_ENTRIES[-3] == ("Nicht gespeichert", UNSTORED_COLOR)
    assert LEGEND_ENTRIES[-2] == ("Nicht genutzt", UNUSED_COLOR)
    assert LEGEND_ENTRIES[-1] == ("Nicht vorhanden", MISSING_COLOR)


# --- Spec 013: "not stored" and shortening ------------------------------------

def _row(*kinds_and_sizes):
    segments, start = [], 0
    for kind, size in kinds_and_sizes:
        segments.append(DiskSegment(kind, start, size))
        start += size
    return segments


def test_unstored_area_above_a_quarter_is_shortened_to_exactly_a_quarter() -> None:
    segments = compress_unstored(_row(("free", 300), (UNSTORED_KIND, 5000), ("free", 0)))
    unstored = segments[1]

    assert unstored.compressed and unstored.size_blocks == 5000
    assert unstored.weight == pytest.approx(100)
    assert unstored.weight / sum(s.weight for s in segments) == pytest.approx(0.25)
    assert segments_display_blocks(segments) == 400


def test_several_unstored_blocks_share_one_factor() -> None:
    segments = compress_unstored(_row(("free", 30), (UNSTORED_KIND, 600), ("partition", 30), (UNSTORED_KIND, 300)))
    assert segments[1].weight == pytest.approx(2 * segments[3].weight)
    assert (segments[1].weight + segments[3].weight) == pytest.approx(20)


def test_small_or_lone_unstored_areas_stay_linear() -> None:
    small = compress_unstored(_row(("free", 300), (UNSTORED_KIND, 100)))
    assert not small[1].compressed and small[1].weight == 100
    lone = compress_unstored(_row((UNSTORED_KIND, 5000)))
    assert not lone[0].compressed
    assert compress_unstored(()) == ()


def test_layout_uses_the_shortened_weight() -> None:
    segments = compress_unstored(_row(("free", 300), (UNSTORED_KIND, 5000)))
    geometries = layout_segments(segments, 5300, 400)
    assert geometries == [(0, 300), (300, 100)]


def test_unstored_colour_label_and_tooltip() -> None:
    plain = DiskSegment(UNSTORED_KIND, 100, 2048)
    short = compress_unstored([DiskSegment("free", 0, 100), plain])[1]

    assert segment_color(plain) == UNSTORED_COLOR
    # Spec 020 (Nachtrag): the middle line says the block has no partition.
    assert segment_label_lines(plain) == ("Nicht gespeichert", "Keiner Partition zugeordnet", "1 MB")
    assert segment_label_lines(short) == ("≈ Nicht gespeichert", "Keiner Partition zugeordnet", "1 MB")
    tooltip = segment_tooltip(short)
    assert tooltip.splitlines()[0] == "Nicht gespeichert"
    assert tooltip.splitlines()[1] == (
        "Keiner Partition zugeordnet; liegt hinter dem Dateiende innerhalb des "
        "Laufwerks laut Laufwerkstabelle"
    )
    assert "VICE" in tooltip and "Größe: 2048 Blöcke" in tooltip
    assert "verkürzt dargestellt" in tooltip
    assert "verkürzt" not in segment_tooltip(plain)


def test_partition_tooltip_names_the_unstored_part() -> None:
    segment = DiskSegment(
        "partition", 0, 100, make_partition(2, 1, 0, 100), True,
        unstored_from_blocks=60, missing_from_blocks=90,
    )
    assert (segment.unstored_blocks, segment.missing_blocks) == (30, 10)
    tooltip = segment_tooltip(segment)
    assert "Nicht gespeichert ab Block 60 (30 Blöcke" in tooltip
    assert "Nicht vorhanden ab Block 90 (10 Blöcke" in tooltip


def test_label_lines_for_partition_free_and_truncated() -> None:
    segments = build_segments(DRIVE56, DRIVE56_SIZE)

    assert segment_label_lines(segments[2]) == ("1: NATIVE#01", "Native", "3.7 MB")
    assert segment_label_lines(segments[1]) == ("0: SYSTEM", "Systempartition", "72 KB")
    assert segment_label_lines(segments[0]) == ("Nicht zugeordnet", "", "192 KB")

    truncated = build_segments(EMPTY_X64SC, EMPTY_X64SC_SIZE)[-1]
    assert segment_label_lines(truncated)[0] == "⚠ 3: 1581"


def test_tooltip_contains_all_details() -> None:
    segments = build_segments(DRIVE56, DRIVE56_SIZE)

    assert segment_tooltip(segments[1]) == (
        "Partition 0: SYSTEM\n"
        "Typ: Systempartition\n"
        "Start: 384 Blöcke\n"
        "Größe: 144 Blöcke (72 KB)"
    )
    assert segment_tooltip(segments[0]) == (
        "Nicht zugeordnet\n"
        "Start: 0 Blöcke\n"
        "Größe: 384 Blöcke (192 KB)"
    )


def test_tooltip_shows_the_placement_reasons_instead_of_the_general_notes() -> None:
    # Spec 028 FR-005: the sentences of the analysis log replace the general lines.
    notes = ("Sie reicht über das Ende der Datei d.dhd hinaus (ab Block 60).",
             "Sie reicht über das Ende der Laufwerkstabelle hinaus (ab Block 90); HD-DOS erreicht diesen Teil nicht.")
    segment = DiskSegment(
        "partition", 0, 100, make_partition(2, 1, 0, 100), True,
        unstored_from_blocks=60, missing_from_blocks=90, placement_notes=notes,
    )
    lines = segment_tooltip(segment).split("\n")
    assert lines[-2:] == ["⚠ " + notes[0], "⚠ " + notes[1]]
    assert "⚠ Reicht über das Dateiende hinaus" not in lines
    assert "⚠ Liegt hinter dem Ende laut Laufwerkstabelle" not in lines
    assert any(line.startswith("Nicht gespeichert ab Block 60") for line in lines)
    plain = DiskSegment("partition", 0, 100, make_partition(2, 1, 0, 100), True, unstored_from_blocks=60)
    assert segment_tooltip(plain).endswith("⚠ Reicht über das Dateiende hinaus")


def test_tooltip_area_lines_show_both_block_counts_on_a_disk_of_a_set() -> None:
    # Spec 028 (Nachtrag): the same place in the CMD block space and on the disk itself.
    segment = DiskSegment(
        "partition", 2128, 4096, make_partition(3, 3, 10320, 4096), True,
        missing_from_blocks=4096, disk_start_block=8192, disk_file_name="luns_entfernt.s01",
    )
    assert "Nicht vorhanden ab Block 12288 (Block 4096 auf luns_entfernt.s01) (" in segment_tooltip(segment)
    single = DiskSegment("partition", 0, 100, make_partition(2, 1, 0, 100), True, missing_from_blocks=90)
    assert "Nicht vorhanden ab Block 90 (10 Blöcke" in segment_tooltip(single)


def test_tooltip_of_truncated_partition_mentions_file_end() -> None:
    truncated = build_segments(EMPTY_X64SC, EMPTY_X64SC_SIZE)[-1]
    tooltip = segment_tooltip(truncated)

    assert "Start: 65808 Blöcke" in tooltip
    assert "Größe: 1600 Blöcke (800 KB)" in tooltip
    assert tooltip.endswith("⚠ Reicht über das Dateiende hinaus")


def test_marker_pixel_is_relative_to_its_block() -> None:
    segments = (
        DiskSegment("free", 0, 100),
        DiskSegment("partition", 100, 100),
        DiskSegment("partition", 200, 800),
    )
    geometries = [(0, 10), (10, 20), (30, 70)]

    assert marker_pixel_in_segments(150.0, segments, geometries) == 20
    assert marker_pixel_in_segments(100.0, segments, geometries) == 10
    # Stays inside the block, leaving room for the 2 px marker.
    assert marker_pixel_in_segments(199.99, segments, geometries) == 28
    assert marker_pixel_in_segments(600.0, segments, geometries) == 65


def test_marker_pixel_outside_all_segments_is_none() -> None:
    segments = (DiskSegment("partition", 0, 100), DiskSegment("partition", 100, 0))
    geometries = [(0, 94), (94, 6)]

    assert marker_pixel_in_segments(100.0, segments, geometries) is None
    assert marker_pixel_in_segments(-1.0, segments, geometries) is None
    assert marker_pixel_in_segments(5.0, (), []) is None


# --- Spec 015: "not used" -----------------------------------------------------

def test_unused_segment_color_label_and_tooltip() -> None:
    segment = DiskSegment(UNUSED_KIND, 60, 40)
    assert segment_color(segment) == UNUSED_COLOR
    assert segment_label_lines(segment) == ("Nicht genutzt", "", "20 KB")
    tooltip = segment_tooltip(segment)
    assert tooltip.splitlines()[:2] == [
        "Nicht genutzt",
        "Hinter dem Ende laut Laufwerkstabelle, für HD-DOS nicht erreichbar",
    ]
    assert "Start: 60 Blöcke" in tooltip and "Größe: 40 Blöcke" in tooltip
    assert "⚠" not in tooltip and "verkürzt dargestellt" not in tooltip


def test_unused_segments_are_shortened_together_with_unstored() -> None:
    segments = compress_unstored(_row(("free", 300), (UNUSED_KIND, 5000)))
    assert segments[1].compressed
    assert segments[1].weight == pytest.approx(100)
    assert segment_label_lines(segments[1])[0] == "≈ Nicht genutzt"
    assert "verkürzt dargestellt" in segment_tooltip(segments[1])

    mixed = compress_unstored(_row(("free", 300), (UNSTORED_KIND, 2000), (UNUSED_KIND, 3000)))
    assert sum(s.weight for s in mixed[1:]) == pytest.approx(100)
    assert mixed[1].weight / mixed[2].weight == pytest.approx(2 / 3)

    lone = compress_unstored(_row((UNUSED_KIND, 5000)))
    assert not lone[0].compressed


def test_partition_tooltip_behind_drive_map_end() -> None:
    partition = make_partition(2, 1, 50, 30)
    inside = DiskSegment("partition", 50, 30, partition, True, unused_from_blocks=60)
    assert inside.unused_blocks == 20
    tooltip = segment_tooltip(inside)
    assert "Nicht genutzt ab Block 60 (20 Blöcke, 10 KB)" in tooltip
    assert "⚠ Liegt hinter dem Ende laut Laufwerkstabelle" in tooltip
    assert "⚠ Reicht über das Dateiende hinaus" not in tooltip
    assert segment_label_lines(inside)[0].startswith("⚠ ")

    beyond = DiskSegment("partition", 50, 80, make_partition(2, 1, 50, 80), True,
                         missing_from_blocks=100, unused_from_blocks=60)
    assert beyond.unused_blocks == 40
    tooltip = segment_tooltip(beyond)
    assert "⚠ Liegt hinter dem Ende laut Laufwerkstabelle" in tooltip
    assert "⚠ Reicht über das Dateiende hinaus" in tooltip


# --- Spec 016: two-row legend with tooltips -----------------------------------

def test_legend_has_partition_row_and_area_row() -> None:
    from cmd_partitionscout.partition_layout import LEGEND_ROWS

    assert len(LEGEND_ROWS) == 2
    assert [label for label, _ in LEGEND_ROWS[0]] == [
        "Systempartition", "Native", "1541", "1571", "1581",
        "1581CPM", "Print Queue", "Foreign", "Unbekannt",
    ]
    assert [label for label, _ in LEGEND_ROWS[1]] == [
        "Nicht zugeordnet", "Nicht gespeichert", "Nicht genutzt", "Nicht vorhanden",
    ]
    assert LEGEND_ROWS[0] + LEGEND_ROWS[1] == LEGEND_ENTRIES


SPEC_016_DESCRIPTIONS = {
    "Systempartition": "Partitionstyp $FF: Partition 0 der CMD HD, immer 144 Blöcke ab Beginn des CMD-Bereichs. Enthält Konfigurationsblock, Laufwerkstabelle, HD-DOS und die Partitionstabelle; keine Benutzerdaten.",
    "Native": "Partitionstyp 1: CMD-eigenes Format mit Unterverzeichnissen und frei wählbarer Größe bis knapp 16 MB.",
    "1541": "Partitionstyp 2: Emulation eines 1541-Diskettenlaufwerks (einseitige 5,25″-Diskette, 683 Sektoren, ca. 170 KB).",
    "1571": "Partitionstyp 3: Emulation eines 1571-Diskettenlaufwerks (doppelseitige 5,25″-Diskette, 1366 Sektoren, ca. 340 KB).",
    "1581": "Partitionstyp 4: Emulation eines 1581-Diskettenlaufwerks (3,5″-Diskette, 3200 Sektoren, ca. 800 KB).",
    "1581CPM": "Partitionstyp 5: 1581-Emulation im CP/M-Format (für CP/M auf dem C128), ca. 800 KB.",
    "Print Queue": "Partitionstyp 6: Druckerwarteschlange. Ist laut Formatbeschreibung in keinem bekannten CMD-DOS umgesetzt.",
    "Foreign": "Partitionstyp 7: Für ein fremdes Betriebssystem reservierter Bereich; HD-DOS greift nicht darauf zu.",
    "Unbekannt": "Partition mit einem Typwert, der keinem bekannten CMD-Partitionstyp entspricht.",
    "Nicht zugeordnet": "Bereich innerhalb eines Datenträgers, der zu keiner Partition gehört (freier Platz).",
    "Nicht gespeichert": "Teil eines Laufwerks laut Laufwerkstabelle hinter dem Ende seiner Datei (Datei kürzer als ihr Bereich). Bei fester Gerätegröße liest VICE hier Nullen. Ein solcher Block gehört zu keiner Partition; nicht gespeicherte Teile einer Partition sind in deren Block schraffiert.",
    "Nicht genutzt": "Teil einer Datei hinter dem Ende ihres Bereichs laut Laufwerkstabelle; für HD-DOS nicht erreichbar.",
    "Nicht vorhanden": "Bereich, der laut Partitionstabelle belegt ist, für den es aber keine Datei gibt (Datei fehlt oder Partition reicht über das Dateiende hinaus).",
}


@pytest.mark.parametrize("label", [label for label, _ in LEGEND_ENTRIES])
def test_legend_tooltip_names_entry_and_gives_spec_description(label) -> None:
    from cmd_partitionscout.partition_layout import legend_tooltip

    lines = legend_tooltip(label).split("\n")
    assert lines[0] == label
    assert " ".join(lines[1:]) == SPEC_016_DESCRIPTIONS[label]
    assert all(len(line) <= 60 for line in lines[1:])


def test_legend_tooltip_of_unknown_label_is_just_the_label() -> None:
    from cmd_partitionscout.partition_layout import legend_tooltip

    assert legend_tooltip("Irgendwas") == "Irgendwas"


# --- Spec 020: drawn blocks and strip colours ------------------------------------

def test_block_geometries_leave_a_gap_between_blocks() -> None:
    from cmd_partitionscout.partition_layout import BLOCK_GAP, block_geometries

    slots = [(0, 100), (100, 50), (150, 250)]
    blocks = block_geometries(slots)

    assert blocks == [(0, 100 - BLOCK_GAP), (100, 50 - BLOCK_GAP), (150, 250)]
    for (x, width), (next_x, _) in pairwise(blocks):
        assert next_x - (x + width) == BLOCK_GAP


def test_block_geometries_drop_the_gap_below_minimum_width() -> None:
    from cmd_partitionscout.partition_layout import block_geometries

    slots = [(0, MIN_BLOCK_WIDTH + 1), (MIN_BLOCK_WIDTH + 1, 3), (MIN_BLOCK_WIDTH + 4, 20)]
    blocks = block_geometries(slots)

    assert blocks[0] == (0, MIN_BLOCK_WIDTH + 1)
    assert blocks[1] == slots[1]
    for (x, width), (slot_x, slot_width) in zip(blocks, slots, strict=True):
        assert x == slot_x and 0 <= width <= slot_width
    assert block_geometries([]) == []


def test_strip_colors_follow_type_and_area() -> None:
    from cmd_partitionscout.partition_layout import (
        FREE_STRIP_COLOR,
        MISSING_STRIP_COLOR,
        UNSTORED_STRIP_COLOR,
        UNUSED_STRIP_COLOR,
        segment_strip_color,
    )

    native = make_partition(1, 1, 100, 50, 0x01)
    odd = make_partition(2, 2, 200, 50, 0x42, "Unbekannt")
    assert segment_strip_color(DiskSegment("partition", 100, 50, native)) == PARTITION_TYPE_COLORS[0x01]
    assert segment_strip_color(DiskSegment("partition", 200, 50, odd)) == UNKNOWN_TYPE_COLOR
    assert segment_strip_color(DiskSegment("free", 0, 10)) == FREE_STRIP_COLOR == "#000000"
    assert segment_strip_color(DiskSegment(UNSTORED_KIND, 0, 10)) == UNSTORED_STRIP_COLOR
    assert segment_strip_color(DiskSegment(UNUSED_KIND, 0, 10)) == UNUSED_STRIP_COLOR
    assert segment_strip_color(DiskSegment("missing", 0, 10)) == MISSING_STRIP_COLOR == "#d00000"
