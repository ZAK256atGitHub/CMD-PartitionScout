"""Qt-free model of a CMD HD made of several SCSI image files (Spec 012).

VICE attaches ``<stem>.s<ID><LUN>`` files next to a ``.dhd`` as further
SCSI devices (the ``.dhd`` is ID 0 / LUN 0). The CMD DOS maps its global
block space onto these devices with the drive map in the configuration
block; this module rebuilds that mapping for display. All block values are
512-byte blocks; "global" means the CMD block space, "local" a disk's own
blocks from its start.

Spec 017: The analysis log (``analysis_log.py``) describes this evaluation
step by step. Any change here must be reflected there (see CLAUDE.md).

Spec 028: ``partition_placements`` names, per partition, the parts that lie
on a region without matching data (behind a file end, on a missing disk,
outside the drive map, behind all files). It derives them from the same
segments as the graphic, so log, tooltip and drawing cannot disagree.
"""

from __future__ import annotations

import stat
from dataclasses import dataclass
from pathlib import Path
from collections.abc import Iterable, Mapping, Sequence

from cmd_partitionscout.partition_layout import (
    FREE_KIND,
    MISSING_KIND,
    PARTITION_KIND,
    UNSTORED_KIND,
    UNUSED_KIND,
    DiskSegment,
    compress_unstored,
    segments_display_blocks,
)
from cmd_partitionscout.partition_model import DeletedEntry, PartitionEntry


BLOCK_SIZE = 512
MAX_SCSI_ID = 6
MAX_LUN = 7
DRIVE_MAP_OFFSET = 0x500
DRIVE_MAP_SLOTS = 0x38
# Spec 013: at most 55 devices; the first $FF slot ends the list and its
# start address is the end of the last device.
DRIVE_MAP_DEVICE_SLOTS = 0x37
DRIVE_MAP_END = 0xFF

NOT_IN_MAP = "not_in_map"
FILE_MISSING = "file_missing"
SHORTENED = "shortened"
NOT_512_ALIGNED = "not_512_aligned"
NO_END_MARKER = "no_end_marker"
# Spec 026: a CMD HD signature behind the chosen one (research R4, D5).
FURTHER_SIGNATURE = "further_signature"
_SIGNATURE_OFFSET = 0x5F0


# Spec 028: reasons why part of a partition has no matching data (research R3).
BEHIND_FILE_END = "behind_file_end"
MISSING_DISK = "missing_disk"
OUTSIDE_DRIVE_MAP = "not_in_map"
BEHIND_TABLE_END = "behind_table_end"
BEHIND_ALL_FILES = "behind_all_files"


@dataclass(frozen=True)
class PlacementReason:
    """One reason of a partition, from global block ``block`` on (data-model.md)."""

    kind: str
    block: int
    file_names: tuple[str, ...] = ()

    @property
    def text(self) -> str:
        """Sentence for log and tooltip (contracts/placement.md)."""
        names = ", ".join(self.file_names)
        several = len(self.file_names) > 1
        at = f"(ab Block {self.block})"
        if self.kind == BEHIND_FILE_END:
            files = f"der Dateien {names}" if several else f"der Datei {names}"
            return f"Sie reicht über das Ende {files} hinaus {at}."
        if self.kind == MISSING_DISK:
            disks = (f"den fehlenden Datenträgern {names}" if several
                     else f"dem fehlenden Datenträger {names}")
            return f"Sie liegt ab Block {self.block} auf {disks}."
        if self.kind == OUTSIDE_DRIVE_MAP:
            verb = "die nicht in der Laufwerkstabelle stehen" if several else "der nicht in der Laufwerkstabelle steht"
            return (f"Sie liegt ab Block {self.block} auf {names}, {verb}; "
                    f"HD-DOS erreicht diesen Teil nicht.")
        if self.kind == BEHIND_TABLE_END:
            return f"Sie reicht über das Ende der Laufwerkstabelle hinaus {at}; HD-DOS erreicht diesen Teil nicht."
        return f"Sie reicht über das Ende der vorhandenen Dateien hinaus {at}."


def further_signature_detail(x_blocks: int) -> str:
    """Detail text of the note for a further signature at X (contracts/app.md)."""
    offset = x_blocks * BLOCK_SIZE + _SIGNATURE_OFFSET
    return (f"Weitere CMD-HD-Signatur bei X = {x_blocks} (Datei ${offset:06X}); "
            "HD-DOS benutzt sie nicht, es nimmt die erste ab X = 0.")


def blocks_for_size(size_bytes: int) -> int:
    """512-byte blocks covering ``size_bytes``; a partial block counts."""
    return -(-max(0, size_bytes) // BLOCK_SIZE)


@dataclass(frozen=True)
class LunFile:
    scsi_id: int
    lun: int
    path: Path
    size_bytes: int

    @property
    def blocks(self) -> int:
        return blocks_for_size(self.size_bytes)


@dataclass(frozen=True)
class DriveMapEntry:
    scsi_id: int
    lun: int
    start_block: int


@dataclass(frozen=True)
class DriveMap:
    """Drive map entries up to the end marker plus the end of the table.

    ``end_block`` is ``None`` when there is no end marker or its start does
    not lie behind the highest entry (Spec 013, research R1/R2).
    """

    entries: tuple[DriveMapEntry, ...]
    end_block: int | None = None
    has_end_marker: bool = True


@dataclass(frozen=True)
class DiskNote:
    kind: str
    short: str
    detail: str
    # Spec 015: neutral notes are shown without "⚠" in grey.
    warning: bool = True


@dataclass(frozen=True)
class DiskLayout:
    scsi_id: int
    lun: int
    file_name: str
    path: Path | None
    file_size_bytes: int
    file_blocks: int
    start_block: int
    owned_end_block: int | None
    display_blocks: int
    in_drive_map: bool
    notes: tuple[DiskNote, ...] = ()
    # Spec 013: the disk with the highest start takes partitions reaching
    # past its area; a 1-block gap behind the file is silently tolerated.
    is_last: bool = False
    gap_tolerated: bool = False

    @property
    def missing(self) -> bool:
        return self.path is None

    @property
    def area_blocks(self) -> int | None:
        """Length of the own area as drawn; the tolerated gap block is left out."""
        if self.gap_tolerated:
            return self.file_blocks
        return self.range_blocks

    @property
    def range_blocks(self) -> int | None:
        """Length of the own area in the block space; ``None`` for the last disk."""
        if self.owned_end_block is None:
            return None
        return max(0, self.owned_end_block - self.start_block)


@dataclass(frozen=True)
class PartitionPart:
    partition: PartitionEntry
    disk_index: int
    local_start: int
    size_blocks: int
    part_number: int = 1
    part_count: int = 1
    disk_numbers: tuple[int, ...] = ()


# --- discovery -------------------------------------------------------------

def lun_suffix_letter(dhd_path: Path) -> str:
    """``S`` when the extension starts with ``D``, else ``s`` (VICE, cmdhd.c)."""
    suffix = dhd_path.suffix
    return "S" if len(suffix) > 1 and suffix[1] == "D" else "s"


def lun_file_name(dhd_path: Path, scsi_id: int, lun: int) -> str:
    if scsi_id == 0 and lun == 0:
        return dhd_path.name
    return f"{dhd_path.stem}.{lun_suffix_letter(dhd_path)}{scsi_id}{lun}"


def find_lun_files(dhd_path: str | Path) -> tuple[LunFile, ...]:
    """The ``.dhd`` (ID 0 / LUN 0) followed by its LUN files in ID/LUN order.

    Names follow VICE exactly: same stem, ``s``/``S`` like the ``d``/``D`` of
    the extension, ID 0-6 and LUN 0-7; ``.s00`` is never used. Only file
    sizes are read.
    """
    path = Path(dhd_path)
    files: list[LunFile] = []
    try:
        files.append(LunFile(0, 0, path, path.stat().st_size))
    except OSError:
        files.append(LunFile(0, 0, path, 0))

    for scsi_id in range(MAX_SCSI_ID + 1):
        for lun in range(MAX_LUN + 1):
            if scsi_id == 0 and lun == 0:
                continue
            candidate = path.with_name(lun_file_name(path, scsi_id, lun))
            try:
                status = candidate.stat()
            except OSError:
                continue
            if not stat.S_ISREG(status.st_mode):
                continue
            files.append(LunFile(scsi_id, lun, candidate, status.st_size))
    return tuple(files)


def read_drive_map(path: str | Path, cmd_hd_start_bytes: int) -> DriveMap | None:
    """Drive map at X*$200 + $500 up to its end marker (Spec 013).

    Slot d holds ID (bits 7-4) / LUN (bits 3-0) at +d, the 24-bit start at
    +$38/+$70/+$A8. Slots 0-55 are read until the first ``$FF``, whose start
    is the end of the table; later slots are ignored. Devices only live in
    slots 0-54; without ``$FF`` up to slot 55 the end is unknown. IDs above 6, LUNs above
    7 and repeated ID/LUN pairs are skipped. ``None`` when the area cannot be
    read.
    """
    try:
        file_path = Path(path)
        offset = cmd_hd_start_bytes + DRIVE_MAP_OFFSET
        if cmd_hd_start_bytes < 0:
            return None
        # A file ending inside the table yields fewer bytes here.
        with file_path.open("rb") as disk_file:
            disk_file.seek(offset)
            data = disk_file.read(0x100)
    except (OSError, ValueError):
        return None
    if len(data) != 0x100:
        return None

    def start_of(slot: int) -> int:
        return (data[slot + 0x38] << 16) | (data[slot + 0x70] << 8) | data[slot + 0xA8]

    entries: list[DriveMapEntry] = []
    seen: set[tuple[int, int]] = set()
    end_block: int | None = None
    has_end_marker = False
    for slot in range(DRIVE_MAP_SLOTS):
        value = data[slot]
        if value == DRIVE_MAP_END:
            has_end_marker = True
            end_block = start_of(slot)
            break
        if slot >= DRIVE_MAP_DEVICE_SLOTS:
            # Slot 55 ($0537) can only hold the end marker, never a device.
            break
        scsi_id, lun = value >> 4, value & 0x0F
        if scsi_id > MAX_SCSI_ID or lun > MAX_LUN or (scsi_id, lun) in seen:
            continue
        seen.add((scsi_id, lun))
        entries.append(DriveMapEntry(scsi_id, lun, start_of(slot)))

    # An end that does not lie behind every start is of no use.
    if end_block is not None and end_block <= max((entry.start_block for entry in entries), default=0):
        end_block = None
    return DriveMap(tuple(entries), end_block, has_end_marker)


def _as_drive_map(drive_map: DriveMap | Sequence[DriveMapEntry] | None) -> DriveMap | None:
    if drive_map is None or isinstance(drive_map, DriveMap):
        return drive_map
    return DriveMap(tuple(drive_map))


# --- layout ----------------------------------------------------------------

def _partition_end(partition: PartitionEntry) -> int:
    return partition.start_scsi_blocks + partition.size_scsi_blocks


@dataclass(frozen=True)
class _DiskPlace:
    """Where one disk lies while ``build_disk_layouts`` runs (Spec 031, data-model.md)."""

    key: tuple[int, int]
    item: LunFile | None
    name: str
    start: int
    blocks: int
    end: int | None
    display: int


def _place_disks(
    files: Mapping[tuple[int, int], LunFile],
    table: DriveMap | None,
) -> tuple[dict[tuple[int, int], int], set[tuple[int, int]]]:
    """Start block per ID/LUN and the keys taken from the drive map.

    Disks from the drive map first; files without an entry are appended
    gap-free behind everything placed so far (at the earliest at the end
    of the table), in ID/LUN order. The area up to the next start needs
    no extra term: that start lies behind it anyway.
    """
    starts: dict[tuple[int, int], int] = {}
    in_map: set[tuple[int, int]] = set()
    for entry in table.entries if table is not None else ():
        key = (entry.scsi_id, entry.lun)
        starts[key] = entry.start_block
        in_map.add(key)
    starts.setdefault((0, 0), 0)

    def file_blocks(key: tuple[int, int]) -> int:
        item = files.get(key)
        return 0 if item is None else item.blocks

    cursor = (table.end_block if table is not None else None) or 0
    for key, start in starts.items():
        cursor = max(cursor, start + file_blocks(key))
    for key in sorted(files):
        if key in starts:
            continue
        starts[key] = cursor
        cursor += file_blocks(key)
    return starts, in_map


def _owned_ends(
    starts: Mapping[tuple[int, int], int],
    table_end: int | None,
) -> tuple[dict[tuple[int, int], int | None], tuple[int, int]]:
    """End of the own area per disk and the key of the last disk by start.

    The own area of a disk ends where the next disk (by start) begins,
    at the latest at the end of the table.
    """
    by_start = sorted(starts, key=lambda key: (starts[key], key))
    owned_end: dict[tuple[int, int], int | None] = {}
    for index, key in enumerate(by_start):
        end = starts[by_start[index + 1]] if index + 1 < len(by_start) else None
        if table_end is not None and table_end > starts[key]:
            end = table_end if end is None else min(end, table_end)
        owned_end[key] = end
    return owned_end, by_start[-1]


def _display_extent(
    item: LunFile | None,
    start: int,
    blocks: int,
    end: int | None,
    is_last: bool,
    partitions: Sequence[PartitionEntry],
) -> tuple[int, bool]:
    """Blocks shown for a disk and whether a gap of one block is tolerated."""
    gap_tolerated = (
        item is not None
        and end is not None
        and end - start - blocks == 1
        and not any(
            partition.start_scsi_blocks <= start + blocks < _partition_end(partition)
            for partition in partitions
        )
    )
    display = blocks if end is None or gap_tolerated else max(blocks, end - start)
    if is_last:
        # Partitions ending before the disk give negative values; 0 covers them.
        reaching = [_partition_end(partition) - start for partition in partitions]
        display = max([display, 0, *reaching])
    return display, gap_tolerated


def _disk_notes(
    place: _DiskPlace,
    table: DriveMap | None,
    in_map: set[tuple[int, int]],
    further_signatures: Sequence[int],
) -> tuple[DiskNote, ...]:
    """Notes on one disk, in the order the views show them."""
    key, item = place.key, place.item
    scsi_id, lun = key
    notes: list[DiskNote] = []
    if key == (0, 0) and table is not None and not table.has_end_marker:
        notes.append(DiskNote(
            NO_END_MARKER,
            "Laufwerkstabelle ohne Endmarke",
            "Die Laufwerkstabelle enthält keine Endmarke ($FF); "
            "das Ende des letzten Datenträgers ist daher unbekannt.",
        ))
    if item is None:
        short = "Datei fehlt" if place.display > 0 else "Datei fehlt – Größe unbekannt"
        notes.append(DiskNote(
            FILE_MISSING,
            short,
            f"Die Laufwerkstabelle nennt ID {scsi_id} / LUN {lun}, aber die Datei {place.name} fehlt.",
        ))
    elif key != (0, 0) and key not in in_map:
        notes.append(DiskNote(
            NOT_IN_MAP,
            "nicht in Laufwerkstabelle",
            f"ID {scsi_id} / LUN {lun} steht nicht in der Laufwerkstabelle der DHD-Datei; "
            f"der Datenträger wurde lückenlos hinter den übrigen angeordnet.",
        ))
    if item is not None and place.end is not None and place.blocks > max(0, place.end - place.start):
        unused = place.blocks - max(0, place.end - place.start)
        amount = "1 Block" if unused == 1 else f"{unused} Blöcke"
        notes.append(DiskNote(
            SHORTENED,
            f"gekürzt eingetragen ({amount} ungenutzt)",
            f"Die Laufwerkstabelle trägt {amount} weniger ein, als die Datei enthält; "
            f"dieser Rest ist für HD-DOS nicht erreichbar.",
            warning=False,
        ))
    if item is not None and item.size_bytes % BLOCK_SIZE:
        notes.append(DiskNote(
            NOT_512_ALIGNED,
            "kein Vielfaches von 512 Byte – von VICE ignoriert",
            f"Die Dateigröße ({item.size_bytes} Byte) ist kein Vielfaches von 512 Byte; "
            f"VICE bindet diese Datei nicht ein. Der angebrochene Block wird mitgezählt.",
        ))
    if key == (0, 0):
        for x_blocks in further_signatures:
            notes.append(DiskNote(FURTHER_SIGNATURE, "weitere Signatur", further_signature_detail(x_blocks)))
    return tuple(notes)


def build_disk_layouts(
    lun_files: Sequence[LunFile],
    drive_map: DriveMap | Sequence[DriveMapEntry] | None,
    partitions: Iterable[PartitionEntry] = (),
    further_signatures: Sequence[int] = (),
) -> tuple[DiskLayout, ...]:
    """Place every disk in the CMD block space (contracts/disk-set.md).

    ``further_signatures`` are the X values of signatures behind the chosen
    one (Spec 026); each gets a note on the DHD file (ID 0/LUN 0). The steps
    are split into helpers (Spec 031): place the disks, find the own areas,
    compute the shown size, collect the notes.
    """
    if not lun_files:
        return ()
    dhd_path = lun_files[0].path
    files = {(item.scsi_id, item.lun): item for item in lun_files}
    partitions = [partition for partition in partitions if partition is not None]
    table = _as_drive_map(drive_map)
    starts, in_map = _place_disks(files, table)
    owned_end, last_key = _owned_ends(starts, table.end_block if table is not None else None)

    layouts: list[DiskLayout] = []
    for key in sorted(starts):
        scsi_id, lun = key
        item = files.get(key)
        start = starts[key]
        blocks = 0 if item is None else item.blocks
        end = owned_end[key]
        is_last = key == last_key
        display, gap_tolerated = _display_extent(item, start, blocks, end, is_last, partitions)
        name = item.path.name if item is not None else lun_file_name(dhd_path, scsi_id, lun)
        place = _DiskPlace(key, item, name, start, blocks, end, display)
        layouts.append(DiskLayout(
            scsi_id=scsi_id,
            lun=lun,
            file_name=name,
            path=None if item is None else item.path,
            file_size_bytes=0 if item is None else item.size_bytes,
            file_blocks=blocks,
            start_block=start,
            owned_end_block=end,
            display_blocks=display,
            in_drive_map=key in in_map,
            notes=_disk_notes(place, table, in_map, further_signatures),
            is_last=is_last,
            gap_tolerated=gap_tolerated,
        ))
    return tuple(layouts)


def available_end_blocks(layouts: Sequence[DiskLayout]) -> int:
    """End of the block space backed by files (``extends_beyond_file_end``).

    Spec 028: the partition hints no longer use this value; they come from
    ``partition_placements`` (research R6).
    """
    ends = [layout.start_block + layout.file_blocks for layout in layouts if not layout.missing]
    return max(ends, default=0)


# --- partitions ------------------------------------------------------------

def _pieces(layouts: Sequence[DiskLayout], start: int, size: int) -> list[tuple[int, int, int]]:
    """``(disk index, local start, size)`` of a block range, cut along the own areas, by block."""
    end = start + size
    pieces: list[tuple[int, int, int]] = []
    for index, layout in enumerate(layouts):
        low = layout.start_block
        # The last disk takes everything reaching past its area (Spec 013).
        high = None if layout.is_last else layout.owned_end_block
        if size == 0:
            if low <= start and (high is None or start < high):
                pieces.append((index, start - low, 0))
            continue
        piece_start = max(start, low)
        piece_end = end if high is None else min(end, high)
        if piece_end > piece_start:
            pieces.append((index, piece_start - low, piece_end - piece_start))
    # The pieces lie in separate areas, so the start of their disk orders them.
    pieces.sort(key=lambda piece: layouts[piece[0]].start_block)
    return pieces


def split_partitions(
    layouts: Sequence[DiskLayout],
    partitions: Iterable[PartitionEntry],
) -> dict[int, tuple[PartitionPart, ...]]:
    """Cut every partition into parts along the own areas of the disks."""
    pieces_by_disk: dict[int, list[PartitionPart]] = {index: [] for index in range(len(layouts))}
    for partition in partitions:
        pieces = _pieces(layouts, partition.start_scsi_blocks, partition.size_scsi_blocks)
        disk_numbers = tuple(piece[0] for piece in pieces)
        for number, (index, local_start, size) in enumerate(pieces, start=1):
            pieces_by_disk[index].append(PartitionPart(
                partition=partition,
                disk_index=index,
                local_start=local_start,
                size_blocks=size,
                part_number=number,
                part_count=len(pieces),
                disk_numbers=disk_numbers,
            ))
    return {index: tuple(parts) for index, parts in pieces_by_disk.items()}


def deleted_ranges(layouts: Sequence[DiskLayout], entry: DeletedEntry) -> dict[int, tuple[int, int]]:
    """Spec 029 (research R5): former area of a remnant, per disk.

    ``disk_index -> (local_start, local_end)`` with ``local_end`` exclusive,
    cut along the disks exactly like a partition with the same start and size.
    A remnant of size 0 covers no block and has no area.
    """
    if entry.size_scsi_blocks <= 0:
        return {}
    return {
        index: (local_start, local_start + size)
        for index, local_start, size in _pieces(layouts, entry.start_scsi_blocks, entry.size_scsi_blocks)
    }


def volume_info(parts_by_disk: Mapping[int, Sequence[PartitionPart]]) -> dict[int, tuple[int, bool]]:
    """``partition_id -> (first disk index, spans several disks)``."""
    info: dict[int, tuple[int, bool]] = {}
    for parts in parts_by_disk.values():
        for part in parts:
            if part.part_number == 1:
                info[part.partition.partition_id] = (part.disk_index, part.part_count > 1)
    return info


def _outside_drive_map(layout: DiskLayout) -> bool:
    """An existing disk without a drive map entry (never the DHD file)."""
    return not layout.missing and not layout.in_drive_map and (layout.scsi_id, layout.lun) != (0, 0)


def partition_placements(
    layouts: Sequence[DiskLayout],
    parts_by_disk: Mapping[int, Sequence[PartitionPart]],
) -> dict[int, tuple[PlacementReason, ...]]:
    """Reasons per partition id for parts without matching data (Spec 028, research R3).

    Only partitions with at least one reason are returned. Reasons are sorted
    by block; neighbouring reasons of the same kind are merged. Zones are the
    ones of the graphic (``build_disk_segments``), evaluated per part.
    """
    found: dict[int, list[PlacementReason]] = {}
    for index, layout in enumerate(layouts):
        parts = parts_by_disk.get(index)
        if not parts:
            continue
        base = layout.start_block
        # Each part on its own: the graphic clamps overlapping parts to their
        # predecessor, which would hide where they really lie.
        segments = [segment for part in parts for segment in build_disk_segments(layout, index, (part,))]  # pragma: no mutate (equivalent: only kind, blocks and partition of the segments are read here, not the disk index)
        for segment in segments:
            partition = segment.partition
            # Only partition segments carry a partition.
            if partition is None or segment.size_blocks <= 0:
                continue
            reasons: list[PlacementReason] = []
            if layout.missing:
                reasons.append(PlacementReason(MISSING_DISK, base + segment.start_blocks, (layout.file_name,)))
            elif _outside_drive_map(layout):
                reasons.append(PlacementReason(OUTSIDE_DRIVE_MAP, base + segment.start_blocks, (layout.file_name,)))
            else:
                # A zone start is only set when the zone holds at least one block.
                if segment.unstored_from_blocks is not None:
                    reasons.append(PlacementReason(
                        BEHIND_FILE_END, base + segment.unstored_from_blocks, (layout.file_name,)))
                if segment.unused_from_blocks is not None:
                    reasons.append(PlacementReason(BEHIND_TABLE_END, base + segment.unused_from_blocks))
                if segment.missing_from_blocks is not None:
                    kind = BEHIND_ALL_FILES if layout.owned_end_block is None else BEHIND_TABLE_END
                    reasons.append(PlacementReason(kind, base + segment.missing_from_blocks))
            if reasons:
                found.setdefault(partition.partition_id, []).extend(reasons)

    result: dict[int, tuple[PlacementReason, ...]] = {}
    for partition_id, reasons in found.items():
        merged: list[PlacementReason] = []
        for reason in sorted(reasons, key=lambda item: item.block):
            if merged and merged[-1].kind == reason.kind:
                previous = merged[-1]
                names = previous.file_names + tuple(
                    name for name in reason.file_names if name not in previous.file_names)
                merged[-1] = PlacementReason(previous.kind, previous.block, names)
            else:
                merged.append(reason)
        result[partition_id] = tuple(merged)
    return result


def build_disk_segments(
    layout: DiskLayout,
    disk_index: int,
    parts: Sequence[PartitionPart],
    placements: Mapping[int, Sequence[PlacementReason]] | None = None,
) -> tuple[DiskSegment, ...]:
    """Gap-free segments over ``[0, display_blocks)`` of one disk (local blocks).

    Zones (Spec 013, research R4): inside the file and its area "free"; the
    part of a file behind its area "unused" (Spec 015); behind the
    end of an existing file inside its area "unstored"; everything else
    (missing file, beyond the area) "missing". Partition parts behind the
    file end get a grey and/or red overlay. Large unstored areas are
    shortened for display.

    Spec 028: parts on a disk outside the drive map are truncated as well;
    with ``placements`` every partition segment carries its sentences.
    """
    total = layout.display_blocks
    outside = _outside_drive_map(layout)
    if total <= 0:
        return ()
    file_end = layout.file_blocks
    area = layout.area_blocks
    if area is not None and not layout.missing:
        unstored_end = max(file_end, area)
    else:
        unstored_end = file_end
    # Parts come from split_partitions: on every disk but the last they stay
    # inside the own area, and the last disk is drawn as long as the
    # partitions reaching into it. So no part reaches past ``total``.

    segments: list[DiskSegment] = []

    def add(kind: str, start: int, end: int) -> None:
        if end > start:
            segments.append(DiskSegment(kind, start, end - start, disk_index=disk_index))

    def add_gap(start: int, end: int) -> None:
        stored_end = file_end if area is None else min(file_end, area)
        add(FREE_KIND, start, min(end, stored_end))
        if area is not None:
            add(UNUSED_KIND, max(start, area), min(end, file_end))
        add(UNSTORED_KIND, max(start, file_end), min(end, unstored_end))
        add(MISSING_KIND, max(start, unstored_end), end)  # unstored_end >= file_end

    cursor = 0
    ordered = sorted(parts, key=lambda part: (part.local_start, part.partition.partition_number))
    for part in ordered:
        # Overlapping entries are clamped to the end of their predecessor.
        start = min(max(part.local_start, cursor), total)
        add_gap(cursor, start)  # adds nothing when start == cursor
        end = min(max(part.local_start + part.size_blocks, start), total)
        partition = part.partition
        unstored_start = max(start, file_end)
        unstored_from = unstored_start if unstored_start < min(end, unstored_end) else None
        missing_start = max(start, unstored_end)
        missing_from = missing_start if missing_start < end else None
        # Spec 015 FR-005: only the last disk can hold a partition part
        # behind its area but inside its file.
        unused_from = None
        if area is not None and not layout.missing:
            unused_start = max(start, area)
            if unused_start < min(end, file_end):
                unused_from = unused_start
        truncated = (
            unstored_from is not None
            or missing_from is not None
            or unused_from is not None
            or partition.extends_beyond_file_end
            or outside
        )
        notes: tuple[str, ...] = ()
        if placements:
            notes = tuple(reason.text for reason in placements.get(partition.partition_id, ()))
        segments.append(DiskSegment(
            PARTITION_KIND,
            start,
            end - start,
            partition,
            truncated,
            disk_index=disk_index,
            part_number=part.part_number,
            part_count=part.part_count,
            missing_from_blocks=missing_from,
            disk_numbers=part.disk_numbers,
            unstored_from_blocks=unstored_from,
            unused_from_blocks=unused_from,
            placement_notes=notes,
            disk_start_block=layout.start_block,
            disk_file_name=layout.file_name,
        ))
        cursor = max(cursor, end)

    add_gap(cursor, total)
    return compress_unstored(segments)


def disk_display_blocks(layout: DiskLayout, segments: Sequence[DiskSegment]) -> int:
    """Length of a disk row for comparing bar widths (shortened, Spec 013 FR-014)."""
    if not segments:
        return layout.display_blocks
    return segments_display_blocks(segments)
