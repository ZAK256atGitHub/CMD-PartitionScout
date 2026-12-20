"""Step 7 of the log: partition table.

Follows partition_table.py (entry_decision, overlapping_pairs) and the placement reasons of disk_set.py.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from cmd_partitionscout.dev_block import DevBlock
from cmd_partitionscout.disk_set import PlacementReason
from cmd_partitionscout.partition_model import (
    PartitionEntry,
    PartitionTableLocation,
    PartitionTableResult,
    PartitionTableSector,
)
from cmd_partitionscout.partition_table import (
    ENTRY_DELETED,
    ENTRY_EMPTY,
    ENTRY_REJECTED_SYSTEM,
    PARTITION_ENTRY_SIZE,
    PARTITION_TABLE_ENTRY_COUNT,
    PARTITION_TYPES,
    CMD_SECTOR_SIZE,
    decode_petascii,
    entry_decision,
    overlapping_pairs,
)
from cmd_partitionscout.analysis_log.model import (
    ERROR,
    HINT,
    INFO,
    LogTarget,
    TARGET_DELETED,
    TARGET_PARTITION,
)
from cmd_partitionscout.analysis_log.drafts import (
    STEP_TITLES,
    StepDraft,
    blocks_text,
    cmd_offset,
    config_field,
    deleted_count,
    file_offset,
    join_values,
    plural,
    raw_text,
)


# --- step 7: partition table -----------------------------------------------

_ABORT_TEXTS = {
    "invalid_chain": "Die Verkettung der Sektoren ist fehlerhaft (Schleife oder ungültiger Verweis); "
                     "das Lesen wurde abgebrochen. Es werden keine Partitionen angezeigt.",
    "unexpected_end_of_file": "Die Datei endet mitten in der Partitionstabelle; das Lesen wurde "
                              "abgebrochen. Es werden keine Partitionen angezeigt.",
    "invalid_table": "Die Partitionstabelle konnte nicht gelesen werden. Es werden keine "
                     "Partitionen angezeigt.",
}


@dataclass(frozen=True)
class _TableContext:
    """What every entry of the table needs (Spec 031: step 7 split into parts)."""

    location: PartitionTableLocation
    success: bool
    by_number: Mapping[int, PartitionEntry]
    placements: Mapping[int, Sequence[PlacementReason]]


def step_partition_table(result: PartitionTableResult, dev_block: DevBlock | None,
                         placements: Mapping[int, Sequence[PlacementReason]] | None = None) -> StepDraft:
    """Step 7. Spec 028: partitions with placement reasons get one hint each."""
    step = StepDraft(STEP_TITLES[6], "")
    location = result.location
    if location is None:
        _table_behind_file_end(step, dev_block)
        return step

    context = _TableContext(
        location,
        result.status == "success",
        {partition.partition_number: partition for partition in result.partitions},
        placements or {},
    )
    step.values = join_values(cmd_offset(0x5E6, 2), file_offset(location.table_byte_offset))
    step.add(INFO, (
        f"Die Partitionstabelle beginnt {location.table_sector_offset} Sektoren hinter dem Beginn "
        f"der CMD-HD."
    ), file_offset(location.table_byte_offset))
    for sector in result.sectors:
        _sector_lines(step, sector, context)
    _table_outcome(step, result)
    return step


def _table_behind_file_end(step: StepDraft, dev_block: DevBlock | None) -> None:
    step.severity = ERROR
    step.result = ("Die Lage der Partitionstabelle zeigt hinter das Dateiende; "
                   "es werden keine Partitionen angezeigt.")
    table_field = config_field(dev_block, 0x5E6) if dev_block is not None else None
    if table_field is not None:
        step.values = join_values(cmd_offset(0x5E6, 2), raw_text(table_field.raw))


def _sector_lines(step: StepDraft, sector: PartitionTableSector, context: _TableContext) -> None:
    """The line of a sector, one line per used entry and the count of the empty ones."""
    sector_index = (sector.byte_offset - context.location.table_byte_offset) // CMD_SECTOR_SIZE
    if sector.next_track == 0 and sector.next_sector == 0xFF:
        link = "Ende der Kette"
    else:
        link = f"weiter mit Sektor {sector.next_sector}"
    step.add(INFO, f"Sektor {sector_index} gelesen; {link}.",
             join_values(file_offset(sector.byte_offset),
                         f"Bytes ${sector.next_track:02X} ${sector.next_sector:02X}"))
    empty = 0
    for entry_slot in range(PARTITION_TABLE_ENTRY_COUNT):
        raw_entry = sector.raw_data[entry_slot * PARTITION_ENTRY_SIZE:(entry_slot + 1) * PARTITION_ENTRY_SIZE]
        number = sector_index * PARTITION_TABLE_ENTRY_COUNT + entry_slot
        offset = sector.byte_offset + entry_slot * PARTITION_ENTRY_SIZE
        if not _entry_line(step, raw_entry, number, offset, context):
            empty += 1
    if empty:
        step.add(INFO, f"{plural(empty, 'leerer Eintrag', 'leere Einträge')} in Sektor "
                       f"{sector_index} übersprungen.")


def _entry_line(step: StepDraft, raw_entry: bytes, number: int, offset: int, context: _TableContext) -> bool:
    """The line of one entry; ``False`` for an empty entry, which gets no line of its own."""
    decision = entry_decision(raw_entry, number, context.location)
    if decision.kind == ENTRY_EMPTY:
        return False
    name = decode_petascii(raw_entry[5:21])
    if decision.kind == ENTRY_DELETED:
        _deleted_line(step, raw_entry, number, offset, name, context.success)
        return True
    values = join_values(file_offset(offset), f"Byte ${raw_entry[2]:02X}")
    if decision.kind == ENTRY_REJECTED_SYSTEM:
        step.add(HINT, f"Eintrag {number}: Systempartition verworfen – {decision.reason}", values)
        return True
    type_name = PARTITION_TYPES.get(raw_entry[2], "Unbekannt")
    start = int.from_bytes(raw_entry[21:24], "big")
    size = int.from_bytes(raw_entry[30:32], "big")
    description = (f"Partition {number} „{name}“, Typ {type_name}, Start bei Block {start}, "
                   f"{blocks_text(size)}")
    _partition_line(step, description, values, number, context)
    return True


def _deleted_line(step: StepDraft, raw_entry: bytes, number: int, offset: int, name: str, success: bool) -> None:
    """Spec 029: remnant of a deleted partition, shown as its own table row."""
    label = f"Eintrag {number} „{name}“" if name else f"Eintrag {number} ohne Namen"
    start = int.from_bytes(raw_entry[21:24], "big")
    size = int.from_bytes(raw_entry[30:32], "big")
    description = (f"{label}: Rest einer gelöschten Partition (Typ-Byte $00), früher Start bei "
                   f"Block {start}, {blocks_text(size)}")
    values = join_values(file_offset(offset), "Byte $00")
    if success:
        step.add(INFO, f"{description} – wird in der Partitionstabelle als gelöscht gezeigt.",
                 values, LogTarget(TARGET_DELETED, number))
    else:
        step.add(INFO, f"{description} – erkannt, wird wegen des Fehlers nicht angezeigt.", values)


def _partition_line(step: StepDraft, description: str, values: str, number: int, context: _TableContext) -> None:
    """A partition entry: taken over with or without a hint, or not shown because of an error."""
    partition = context.by_number.get(number) if context.success else None
    if partition is None:
        step.add(INFO, f"{description} – erkannt, wird wegen des Fehlers nicht angezeigt.", values)
        return
    target = LogTarget(TARGET_PARTITION, partition.partition_id)
    if partition.size_scsi_blocks == 0:
        # Spec 029 (research R9): kept and shown, but worth a hint; it
        # covers no block, so it has no placement reasons.
        step.add(HINT, f"{description} – übernommen. Sie ist laut Partitionstabelle 0 Blöcke groß.",
                 values, target)
    elif reasons := context.placements.get(partition.partition_id):
        sentences = " ".join(reason.text for reason in reasons)
        step.add(HINT, f"{description} – übernommen. {sentences}", values, target)
    else:
        step.add(INFO, f"{description} – übernommen.", values, target)


def _table_outcome(step: StepDraft, result: PartitionTableResult) -> None:
    """Abort with an error, or the overlaps and the number of partitions found."""
    if result.status != "success":
        step.add(ERROR, _ABORT_TEXTS.get(result.status, _ABORT_TEXTS["invalid_table"]),
                 "" if result.stop_offset is None else file_offset(result.stop_offset))
        step.severity = ERROR
        step.result = "Die Partitionstabelle ist fehlerhaft; es werden keine Partitionen angezeigt."
        return
    for first, second in overlapping_pairs(result.partitions):
        step.add(HINT, f"Partition {first.partition_number} und Partition {second.partition_number} "
                       f"überschneiden sich.",
                 target=LogTarget(TARGET_PARTITION, second.partition_id))
    step.result = f"{plural(len(result.partitions), 'Partition', 'Partitionen')} gefunden"
    if result.deleted:
        step.result += f", dazu {deleted_count(len(result.deleted))}"
    step.result += "."
