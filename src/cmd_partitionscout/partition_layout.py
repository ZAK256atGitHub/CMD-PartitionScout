"""Qt-free layout of partitions inside the graphic disk bar (Spec 010).

The file is split into contiguous segments (partitions and unallocated
areas) in file order; ``layout_segments`` turns them into gap-free,
non-overlapping pixel ranges with a minimum block width.
"""

from __future__ import annotations

import textwrap
from dataclasses import dataclass, replace
from collections.abc import Sequence

from cmd_partitionscout.disk_layout import format_size
from cmd_partitionscout.graphic_colors import LIGHT, GraphicColors
from cmd_partitionscout.partition_model import PartitionEntry


BLOCK_SIZE = 512
MIN_BLOCK_WIDTH = 6

PARTITION_KIND = "partition"
FREE_KIND = "free"
MISSING_KIND = "missing"
UNUSED_KIND = "unused"
UNSTORED_KIND = "unstored"
FREE_LABEL = "Nicht zugeordnet"
MISSING_LABEL = "Nicht vorhanden"
UNSTORED_LABEL = "Nicht gespeichert"
COMPRESSED_PREFIX = "≈ "
UNSTORED_EXPLANATION = "Bei fester Gerätegröße liest VICE hier Nullen"
# Spec 020 (Nachtrag): a separate "not stored" block never belongs to a
# partition; unstored parts of partitions are hatched inside their block.
UNSTORED_UNASSIGNED_LINE = "Keiner Partition zugeordnet"
UNSTORED_UNASSIGNED_NOTE = (
    "Keiner Partition zugeordnet; liegt hinter dem Dateiende innerhalb des "
    "Laufwerks laut Laufwerkstabelle"
)
COMPRESSED_NOTE = "verkürzt dargestellt"
# Spec 013 FR-012: unstored areas take at most this share of a bar.
UNSTORED_MAX_SHARE = 0.25
# Spec 015: part of a file behind its area in the drive map.
UNUSED_LABEL = "Nicht genutzt"
UNUSED_EXPLANATION = "Hinter dem Ende laut Laufwerkstabelle, für HD-DOS nicht erreichbar"
BEHIND_TABLE_END_NOTE = "⚠ Liegt hinter dem Ende laut Laufwerkstabelle"
TRUNCATED_PREFIX = "⚠ "
TRUNCATED_NOTE = "⚠ Reicht über das Dateiende hinaus"

PARTITION_TYPE_COLORS: dict[int, str] = {
    0xFF: "#9db4d8",  # Systempartition
    0x01: "#a8d5a2",  # Native
    0x02: "#f3d38a",  # 1541
    0x03: "#f0b07a",  # 1571
    0x04: "#e59a9a",  # 1581
    0x05: "#c9a6e0",  # 1581CPM
    0x06: "#8fd3d0",  # Print Queue
    0x07: "#d9c7a8",  # Foreign
}
UNKNOWN_TYPE_COLOR = "#c8c8c8"

# Spec 020: each block is a coloured strip on top of a plain body; neighbouring
# blocks are separated by a narrow gap in the row colour.
STRIP_HEIGHT = 10
BLOCK_GAP = 2

# Spec 016: the legend has two rows, partition types and special areas.
PARTITION_LEGEND_ENTRIES: tuple[tuple[str, str], ...] = (
    ("Systempartition", PARTITION_TYPE_COLORS[0xFF]),
    ("Native", PARTITION_TYPE_COLORS[0x01]),
    ("1541", PARTITION_TYPE_COLORS[0x02]),
    ("1571", PARTITION_TYPE_COLORS[0x03]),
    ("1581", PARTITION_TYPE_COLORS[0x04]),
    ("1581CPM", PARTITION_TYPE_COLORS[0x05]),
    ("Print Queue", PARTITION_TYPE_COLORS[0x06]),
    ("Foreign", PARTITION_TYPE_COLORS[0x07]),
    ("Unbekannt", UNKNOWN_TYPE_COLOR),
)
AREA_LEGEND_ENTRIES: tuple[tuple[str, str], ...] = (
    (FREE_LABEL, LIGHT.free_fill),
    (UNSTORED_LABEL, LIGHT.unstored_fill),
    (UNUSED_LABEL, LIGHT.unused_fill),
    (MISSING_LABEL, LIGHT.missing_fill),
)
LEGEND_ROWS: tuple[tuple[tuple[str, str], ...], ...] = (
    PARTITION_LEGEND_ENTRIES,
    AREA_LEGEND_ENTRIES,
)
LEGEND_ENTRIES: tuple[tuple[str, str], ...] = PARTITION_LEGEND_ENTRIES + AREA_LEGEND_ENTRIES


def legend_fill_colors(colors: GraphicColors = LIGHT) -> dict[str, str]:
    """Swatch colour per legend entry; only the special areas depend on the theme."""
    return dict(PARTITION_LEGEND_ENTRIES) | {
        FREE_LABEL: colors.free_fill,
        UNSTORED_LABEL: colors.unstored_fill,
        UNUSED_LABEL: colors.unused_fill,
        MISSING_LABEL: colors.missing_fill,
    }


def legend_strip_colors(colors: GraphicColors = LIGHT) -> dict[str, str]:
    """Spec 020: strip colour shown on top of the special area swatches."""
    return {
        FREE_LABEL: colors.free_strip,
        UNSTORED_LABEL: colors.unstored_strip,
        UNUSED_LABEL: colors.unused_strip,
        MISSING_LABEL: colors.missing_strip,
    }


# Spec 016 FR-005: tooltip descriptions of the legend entries.
LEGEND_DESCRIPTIONS: dict[str, str] = {
    "Systempartition": (
        "Partitionstyp $FF: Partition 0 der CMD HD, immer 144 Blöcke ab Beginn des "
        "CMD-Bereichs. Enthält Konfigurationsblock, Laufwerkstabelle, HD-DOS und die "
        "Partitionstabelle; keine Benutzerdaten."
    ),
    "Native": (
        "Partitionstyp 1: CMD-eigenes Format mit Unterverzeichnissen und frei wählbarer "
        "Größe bis knapp 16 MB."
    ),
    "1541": (
        "Partitionstyp 2: Emulation eines 1541-Diskettenlaufwerks (einseitige "
        "5,25″-Diskette, 683 Sektoren, ca. 170 KB)."
    ),
    "1571": (
        "Partitionstyp 3: Emulation eines 1571-Diskettenlaufwerks (doppelseitige "
        "5,25″-Diskette, 1366 Sektoren, ca. 340 KB)."
    ),
    "1581": (
        "Partitionstyp 4: Emulation eines 1581-Diskettenlaufwerks (3,5″-Diskette, "
        "3200 Sektoren, ca. 800 KB)."
    ),
    "1581CPM": "Partitionstyp 5: 1581-Emulation im CP/M-Format (für CP/M auf dem C128), ca. 800 KB.",
    "Print Queue": (
        "Partitionstyp 6: Druckerwarteschlange. Ist laut Formatbeschreibung in keinem "
        "bekannten CMD-DOS umgesetzt."
    ),
    "Foreign": (
        "Partitionstyp 7: Für ein fremdes Betriebssystem reservierter Bereich; HD-DOS "
        "greift nicht darauf zu."
    ),
    "Unbekannt": "Partition mit einem Typwert, der keinem bekannten CMD-Partitionstyp entspricht.",
    FREE_LABEL: "Bereich innerhalb eines Datenträgers, der zu keiner Partition gehört (freier Platz).",
    UNSTORED_LABEL: (
        "Teil eines Laufwerks laut Laufwerkstabelle hinter dem Ende seiner Datei (Datei "
        "kürzer als ihr Bereich). Bei fester Gerätegröße liest VICE hier Nullen. "
        "Ein solcher Block gehört zu keiner Partition; nicht gespeicherte Teile einer "
        "Partition sind in deren Block schraffiert."
    ),
    UNUSED_LABEL: (
        "Teil einer Datei hinter dem Ende ihres Bereichs laut Laufwerkstabelle; für "
        "HD-DOS nicht erreichbar."
    ),
    MISSING_LABEL: (
        "Bereich, der laut Partitionstabelle belegt ist, für den es aber keine Datei gibt "
        "(Datei fehlt oder Partition reicht über das Dateiende hinaus)."
    ),
}
LEGEND_TOOLTIP_WIDTH = 60


def legend_tooltip(label: str) -> str:
    """Name and wrapped description of a legend entry (Spec 016 FR-005)."""
    description = LEGEND_DESCRIPTIONS.get(label)
    if description is None:
        return label
    return "\n".join([label, *textwrap.wrap(description, LEGEND_TOOLTIP_WIDTH, break_on_hyphens=False)])


@dataclass(frozen=True)
class DiskSegment:
    kind: str
    start_blocks: int
    size_blocks: int
    partition: PartitionEntry | None = None
    truncated: bool = False
    # Spec 012: disk row, "part x of n" of a spanning partition, start of
    # the area behind the file end (local blocks) and the disks it spans.
    disk_index: int = 0
    part_number: int = 1
    part_count: int = 1
    missing_from_blocks: int | None = None
    disk_numbers: tuple[int, ...] = ()
    # Spec 013: start of the grey "not stored" overlay of a partition part
    # and the shortened display length of an unstored block.
    unstored_from_blocks: int | None = None
    display_blocks: float | None = None
    # Spec 015: start of the cross-hatched overlay of a partition part that
    # lies behind the area of the last disk but inside its file.
    unused_from_blocks: int | None = None
    # Spec 028: sentences of the partition's placement reasons (same as the log).
    placement_notes: tuple[str, ...] = ()
    # Spec 028: start (global) and file of the disk, for block numbers in both counts.
    disk_start_block: int = 0
    disk_file_name: str = ""

    @property
    def key(self) -> tuple:
        # All parts of one partition share the key, so one selection
        # highlights them in every disk row.
        if self.kind == PARTITION_KIND and self.partition is not None:
            return (PARTITION_KIND, self.partition.partition_id)
        return (self.kind, self.disk_index, self.start_blocks)

    @property
    def size_bytes(self) -> int:
        return self.size_blocks * BLOCK_SIZE

    @property
    def is_free(self) -> bool:
        return self.kind == FREE_KIND

    @property
    def is_missing(self) -> bool:
        return self.kind == MISSING_KIND

    @property
    def is_unused(self) -> bool:
        return self.kind == UNUSED_KIND

    @property
    def is_compressible(self) -> bool:
        """Blocks shortened together for display (Spec 013 FR-012, Spec 015 FR-007)."""
        return self.kind in (UNSTORED_KIND, UNUSED_KIND)

    @property
    def is_unstored(self) -> bool:
        return self.kind == UNSTORED_KIND

    @property
    def compressed(self) -> bool:
        return self.display_blocks is not None

    @property
    def weight(self) -> float:
        """Length used for the pixel width (shortened unstored blocks)."""
        if self.display_blocks is None:
            return float(max(0, self.size_blocks))
        return max(0.0, self.display_blocks)

    @property
    def missing_blocks(self) -> int:
        """Blocks of a partition part that are not present (red overlay)."""
        if self.missing_from_blocks is None:
            return 0
        return max(0, self.start_blocks + self.size_blocks - self.missing_from_blocks)

    @property
    def unstored_blocks(self) -> int:
        """Blocks of a partition part that are not stored (grey overlay)."""
        if self.unstored_from_blocks is None:
            return 0
        end = self.start_blocks + self.size_blocks
        if self.missing_from_blocks is not None:
            end = min(end, self.missing_from_blocks)
        return max(0, end - self.unstored_from_blocks)

    @property
    def unused_blocks(self) -> int:
        """Blocks of a partition part behind the drive map end (cross-hatched)."""
        if self.unused_from_blocks is None:
            return 0
        end = self.start_blocks + self.size_blocks
        for limit in (self.unstored_from_blocks, self.missing_from_blocks):
            if limit is not None:
                end = min(end, limit)
        return max(0, end - self.unused_from_blocks)


def total_blocks_for_size(file_size_bytes: int) -> int:
    """Number of 512-byte blocks covering the file (a partial block counts)."""
    file_size_bytes = max(0, file_size_bytes)
    return -(-file_size_bytes // BLOCK_SIZE)


def build_segments(
    partitions: Sequence[PartitionEntry],
    file_size_bytes: int,
) -> tuple[DiskSegment, ...]:
    """Split the file into partition and unallocated segments in file order."""
    total_blocks = total_blocks_for_size(file_size_bytes)
    if total_blocks == 0:
        return ()

    ordered = sorted(
        (partition for partition in partitions if partition is not None),
        key=lambda partition: (partition.start_scsi_blocks, partition.partition_number),
    )

    segments: list[DiskSegment] = []
    cursor = 0
    for partition in ordered:
        # A partition starting behind the file end has nothing to draw.
        if partition.start_scsi_blocks >= total_blocks:
            continue
        # Overlapping entries are clamped to the end of their predecessor.
        start = max(partition.start_scsi_blocks, cursor)
        if start >= total_blocks:
            start = total_blocks
        if start > cursor:
            segments.append(DiskSegment(FREE_KIND, cursor, start - cursor))

        raw_end = partition.start_scsi_blocks + partition.size_scsi_blocks
        end = min(max(raw_end, start), total_blocks)
        truncated = partition.extends_beyond_file_end or raw_end > total_blocks
        segments.append(DiskSegment(PARTITION_KIND, start, end - start, partition, truncated))
        cursor = max(cursor, end)

    if cursor < total_blocks:
        segments.append(DiskSegment(FREE_KIND, cursor, total_blocks - cursor))

    return tuple(segments)


def compress_unstored(
    segments: Sequence[DiskSegment],
    max_share: float = UNSTORED_MAX_SHARE,
) -> tuple[DiskSegment, ...]:
    """Shorten the unstored and unused blocks of one row to ``max_share`` of it.

    Spec 013 FR-012, Spec 015 FR-007: all such blocks are scaled by the same
    factor; a row made only of them is left alone.
    """
    unstored = sum(segment.size_blocks for segment in segments if segment.is_compressible)
    rest = sum(segment.size_blocks for segment in segments if not segment.is_compressible)
    if unstored <= 0 or rest <= 0 or not 0 < max_share < 1:
        return tuple(segments)
    target = rest * max_share / (1 - max_share)
    if unstored <= target:
        return tuple(segments)
    factor = target / unstored
    return tuple(
        replace(segment, display_blocks=segment.size_blocks * factor) if segment.is_compressible else segment
        for segment in segments
    )


def segments_display_blocks(segments: Sequence[DiskSegment]) -> int:
    """Length of a row after shortening, for comparing bar widths (FR-014)."""
    return round(sum(segment.weight for segment in segments))


def layout_segments(
    segments: Sequence[DiskSegment],
    total_blocks: int,
    bar_width: int,
    min_width: int = MIN_BLOCK_WIDTH,
) -> list[tuple[int, int]]:
    """Return ``(x, width)`` per segment: gap-free, non-overlapping, filling the bar."""
    count = len(segments)
    if count == 0:
        return []
    bar_width = max(0, bar_width)
    min_width = max(0, min_width)

    if bar_width < count * min_width or total_blocks <= 0:
        widths = _equal_split(bar_width, count)
    else:
        widths = _proportional_widths(segments, bar_width, min_width)

    geometries: list[tuple[int, int]] = []
    x = 0
    for width in widths:
        geometries.append((x, width))
        x += width
    return geometries


def _equal_split(bar_width: int, count: int) -> list[int]:
    base, remainder = divmod(bar_width, count)
    return [base + (1 if index < remainder else 0) for index in range(count)]


def _proportional_widths(
    segments: Sequence[DiskSegment],
    bar_width: int,
    min_width: int,
) -> list[int]:
    sizes = [segment.weight for segment in segments]
    # Water filling: blocks below the minimum (plus one pixel of rounding
    # headroom) get exactly the minimum; the rest share what is left
    # proportionally to their size.
    fixed: set[int] = set()
    while True:
        free_width = bar_width - len(fixed) * min_width
        free_blocks = sum(size for index, size in enumerate(sizes) if index not in fixed)
        newly_fixed = {
            index
            for index, size in enumerate(sizes)
            if index not in fixed
            and (free_blocks == 0 or size * free_width / free_blocks < min_width + 1)
        }
        if not newly_fixed:
            break
        fixed |= newly_fixed
        if len(fixed) == len(sizes):
            return _equal_split(bar_width, len(sizes))

    ideal: list[float] = []
    for index, size in enumerate(sizes):
        if index in fixed:
            ideal.append(float(min_width))
        else:
            ideal.append(size * free_width / free_blocks)

    # Cumulative rounding keeps every boundary within half a pixel.
    widths: list[int] = []
    cumulative = 0.0
    previous_boundary = 0
    for value in ideal:
        cumulative += value
        boundary = round(cumulative)
        widths.append(boundary - previous_boundary)
        previous_boundary = boundary
    widths[-1] += bar_width - previous_boundary
    return widths


def marker_pixel_in_segments(
    position_blocks: float,
    segments: Sequence[DiskSegment],
    geometries: Sequence[tuple[int, int]],
    marker_width: int = 2,
) -> int | None:
    """Pixel of the CMD-HD marker inside the block that holds its position.

    The marker is placed proportionally within that block, so it stays inside
    the right block even when minimum widths distort the bar. Returns ``None``
    when no segment with a size contains the position.
    """
    for segment, (x, width) in zip(segments, geometries, strict=True):
        if segment.size_blocks <= 0 or width <= 0:
            continue
        end = segment.start_blocks + segment.size_blocks
        if segment.start_blocks <= position_blocks < end:
            fraction = (position_blocks - segment.start_blocks) / segment.size_blocks
            pixel = x + round(fraction * width)
            return max(x, min(pixel, x + width - marker_width))
    return None


def block_geometries(
    slots: Sequence[tuple[int, int]],
    gap: int = BLOCK_GAP,
    min_width: int = MIN_BLOCK_WIDTH,
) -> list[tuple[int, int]]:
    """Drawn ``(x, width)`` per slot: the gap is taken from the right of every
    slot but the last, unless the block would fall below ``min_width`` (Spec 020).
    """
    blocks: list[tuple[int, int]] = []
    last = len(slots) - 1
    for index, (x, width) in enumerate(slots):
        if index < last and width - gap >= min_width:
            width -= gap
        blocks.append((x, width))
    return blocks


def segment_strip_color(segment: DiskSegment, colors: GraphicColors = LIGHT) -> str:
    """Colour of the strip on top of a block (Spec 020)."""
    if segment.is_missing:
        return colors.missing_strip
    if segment.is_unused:
        return colors.unused_strip
    if segment.is_unstored:
        return colors.unstored_strip
    if segment.is_free or segment.partition is None:
        return colors.free_strip
    return PARTITION_TYPE_COLORS.get(segment.partition.partition_type, UNKNOWN_TYPE_COLOR)


def segment_color(segment: DiskSegment, colors: GraphicColors = LIGHT) -> str:
    if segment.is_missing:
        return colors.missing_fill
    if segment.is_unused:
        return colors.unused_fill
    if segment.is_unstored:
        return colors.unstored_fill
    if segment.is_free or segment.partition is None:
        return colors.free_fill
    return PARTITION_TYPE_COLORS.get(segment.partition.partition_type, UNKNOWN_TYPE_COLOR)


def segment_label_lines(segment: DiskSegment) -> tuple[str, str, str]:
    size_text = format_size(segment.size_bytes)
    if segment.is_missing:
        return (MISSING_LABEL, "", size_text)
    if segment.is_unstored or segment.is_unused:
        prefix = COMPRESSED_PREFIX if segment.compressed else ""
        if segment.is_unstored:
            return (f"{prefix}{UNSTORED_LABEL}", UNSTORED_UNASSIGNED_LINE, size_text)
        return (f"{prefix}{UNUSED_LABEL}", "", size_text)
    if segment.is_free or segment.partition is None:
        return (FREE_LABEL, "", size_text)
    partition = segment.partition
    prefix = TRUNCATED_PREFIX if segment.truncated else ""
    if segment.part_count > 1:
        size_text = f"{size_text} (Teil {segment.part_number}/{segment.part_count})"
    return (
        f"{prefix}{partition.partition_number}: {partition.partition_name}",
        partition.partition_type_name,
        size_text,
    )


def _area_tooltip(label: str, segment: DiskSegment) -> list[str]:
    return [
        label,
        f"Start: {segment.start_blocks} Blöcke",
        f"Größe: {segment.size_blocks} Blöcke ({format_size(segment.size_bytes)})",
    ]


def _block_ref(segment: DiskSegment, local_block: int) -> str:
    """Block in the CMD block space and, for a disk of a set, on the disk itself (Spec 028)."""
    if not segment.disk_file_name:
        return f"Block {local_block}"
    return (f"Block {segment.disk_start_block + local_block} "
            f"(Block {local_block} auf {segment.disk_file_name})")


def segment_tooltip(segment: DiskSegment) -> str:
    if segment.is_missing:
        return "\n".join(_area_tooltip(MISSING_LABEL, segment))
    if segment.is_unstored or segment.is_unused:
        if segment.is_unstored:
            lines = _area_tooltip(UNSTORED_LABEL, segment)
            lines.insert(1, UNSTORED_UNASSIGNED_NOTE)
            lines.insert(2, UNSTORED_EXPLANATION)
        else:
            lines = _area_tooltip(UNUSED_LABEL, segment)
            lines.insert(1, UNUSED_EXPLANATION)
        if segment.compressed:
            lines.append(COMPRESSED_NOTE)
        return "\n".join(lines)
    if segment.is_free or segment.partition is None:
        lines = [
            FREE_LABEL,
            f"Start: {segment.start_blocks} Blöcke",
            f"Größe: {segment.size_blocks} Blöcke ({format_size(segment.size_bytes)})",
        ]
        return "\n".join(lines)

    partition = segment.partition
    # The tooltip shows the values of the table entry, not the clipped ones.
    lines = [
        f"Partition {partition.partition_number}: {partition.partition_name}",
        f"Typ: {partition.partition_type_name}",
        f"Start: {partition.start_scsi_blocks} Blöcke",
        f"Größe: {partition.size_scsi_blocks} Blöcke "
        f"({format_size(partition.size_scsi_blocks * BLOCK_SIZE)})",
    ]
    if segment.part_count > 1:
        disks = ", ".join(str(number) for number in segment.disk_numbers)
        lines.append(f"Teil {segment.part_number} von {segment.part_count} – Datenträger {disks}")
        lines.append(
            f"Größe dieses Teils: {segment.size_blocks} Blöcke ({format_size(segment.size_bytes)})"
        )
    if segment.unused_from_blocks is not None and segment.unused_blocks > 0:
        lines.append(
            f"{UNUSED_LABEL} ab {_block_ref(segment, segment.unused_from_blocks)} "
            f"({segment.unused_blocks} Blöcke, {format_size(segment.unused_blocks * BLOCK_SIZE)})"
        )
    if segment.unstored_from_blocks is not None and segment.unstored_blocks > 0:
        lines.append(
            f"{UNSTORED_LABEL} ab {_block_ref(segment, segment.unstored_from_blocks)} "
            f"({segment.unstored_blocks} Blöcke, {format_size(segment.unstored_blocks * BLOCK_SIZE)})"
        )
    if segment.missing_from_blocks is not None and segment.missing_blocks > 0:
        lines.append(
            f"{MISSING_LABEL} ab {_block_ref(segment, segment.missing_from_blocks)} "
            f"({segment.missing_blocks} Blöcke, {format_size(segment.missing_blocks * BLOCK_SIZE)})"
        )
    behind_table_end = segment.unused_blocks > 0
    behind_file_end = (
        segment.unstored_blocks > 0
        or segment.missing_blocks > 0
        or partition.extends_beyond_file_end
    )
    if segment.placement_notes:
        # Spec 028 FR-005: the reasons replace the general notes.
        lines.extend(TRUNCATED_PREFIX + note for note in segment.placement_notes)
        return "\n".join(lines)
    if behind_table_end:
        lines.append(BEHIND_TABLE_END_NOTE)
    if segment.truncated and (behind_file_end or not behind_table_end):
        lines.append(TRUNCATED_NOTE)
    return "\n".join(lines)
