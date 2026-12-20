"""Reading of the CMD partition table of a DHD file.

Spec 017: The analysis log (``analysis_log.py``) describes this evaluation
step by step. Any change here must be reflected there (see CLAUDE.md).
"""

from __future__ import annotations

from itertools import pairwise
import logging
from dataclasses import dataclass
from pathlib import Path
from collections.abc import Sequence

from cmd_partitionscout.partition_model import (
    DeletedEntry,
    PartitionEntry,
    PartitionIdGenerator,
    PartitionTableLocation,
    PartitionTableResult,
    PartitionTableSector,
)


SCSI_BLOCK_SIZE = 512
CMD_SECTOR_SIZE = 256
PARTITION_ENTRY_SIZE = 32
PARTITION_TABLE_ENTRY_COUNT = 8
PARTITION_TABLE_TRACK = 1
PARTITION_TABLE_SECTOR_COUNT = 32
SYSTEM_PARTITION_TYPE = 0xFF
# Fields of a 32-byte entry of the partition table.
NAME_BYTES = slice(5, 21)
START_BYTES = slice(21, 24)
SIZE_BYTES = slice(30, 32)  # pragma: no mutate (equivalent: an entry has 32 bytes, so the slice cannot reach further)
logger = logging.getLogger(__name__)

PARTITION_TYPES = {
    0x00: "Keine Partition",
    0x01: "Native",
    0x02: "1541",
    0x03: "1571",
    0x04: "1581",
    0x05: "1581CPM",
    0x06: "Print Queue",
    0x07: "Foreign",
    0xFF: "Systempartition",
}


def _big_endian(data: bytes) -> int:
    return int.from_bytes(data, "big")  # pragma: no mutate (equivalent: byteorder defaults to "big" from Python 3.11 on)


def scsi_blocks_to_bytes(block_count: int) -> int:
    return max(0, block_count) * SCSI_BLOCK_SIZE


def cmd_sectors_to_bytes(sector_count: int) -> int:
    return max(0, sector_count) * CMD_SECTOR_SIZE


def decode_petascii(raw_name: bytes) -> str:
    trimmed = raw_name.rstrip(b"\xa0").rstrip(b"\x00")
    if not trimmed:
        return ""

    decoded = bytearray()
    for value in trimmed:
        if 0xC1 <= value <= 0xDA:
            # Shifted letters are shown as lower case a-z.
            decoded.append(value - 0x60)
        else:
            decoded.append(value)

    return decoded.decode("latin-1", errors="replace")  # pragma: no mutate (equivalent: latin-1 decodes every byte, so the error handler is never used; codec names ignore case)


def find_partition_table_location(path: str | Path, cmd_hd_start_bytes: int) -> PartitionTableLocation | None:
    file_path = Path(path)
    try:
        file_size = file_path.stat().st_size
        configuration_offset = cmd_hd_start_bytes + 0x500
        # A file ending before $E6/$E7 yields fewer than two bytes here.
        with file_path.open("rb") as disk_file:
            disk_file.seek(configuration_offset + 0xE6)
            table_value = disk_file.read(2)

        if len(table_value) != 2:
            return None

        table_sector_offset = _big_endian(table_value)
        table_byte_offset = cmd_hd_start_bytes + cmd_sectors_to_bytes(table_sector_offset)

        if table_byte_offset < 0 or table_byte_offset + 256 > file_size:
            return None

        return PartitionTableLocation(
            cmd_hd_start_bytes=cmd_hd_start_bytes,
            table_sector_offset=table_sector_offset,
            table_byte_offset=table_byte_offset,
        )
    except (OSError, ValueError):
        return None


ENTRY_EMPTY = "empty"
ENTRY_DELETED = "deleted"
ENTRY_ACCEPTED = "accepted"
ENTRY_REJECTED_SYSTEM = "rejected_system"


@dataclass(frozen=True)
class EntryDecision:
    """How a 32-byte entry of the partition table is read (Spec 017)."""

    kind: str
    reason: str = ""


def entry_decision(raw_entry: bytes, partition_number: int, location: PartitionTableLocation) -> EntryDecision:
    """Decision rule shared by ``read_partition_table`` and the analysis log."""
    partition_type = raw_entry[2]
    if partition_type == 0x00:
        # Spec 029 (research R1): HD-Tools deletes a partition by clearing
        # only the type byte; name, start and size remain as a remnant.
        # A name of only $00/$A0 padding carries no information.
        has_name = any(byte not in (0x00, 0xA0) for byte in raw_entry[NAME_BYTES])
        if has_name or any(raw_entry[START_BYTES]) or any(raw_entry[SIZE_BYTES]):
            return EntryDecision(ENTRY_DELETED)
        return EntryDecision(ENTRY_EMPTY)
    if partition_type == SYSTEM_PARTITION_TYPE:
        # Only partition 0 can be the system partition, and it always
        # starts at X*$200.
        if partition_number != 0:
            return EntryDecision(
                ENTRY_REJECTED_SYSTEM,
                "Nur Partition 0 kann die Systempartition sein.",
            )
        start_scsi_blocks = _big_endian(raw_entry[START_BYTES])
        if scsi_blocks_to_bytes(start_scsi_blocks) != location.cmd_hd_start_bytes:
            return EntryDecision(
                ENTRY_REJECTED_SYSTEM,
                "Die Systempartition beginnt nicht am Anfang der CMD-HD.",
            )
    return EntryDecision(ENTRY_ACCEPTED)


def overlapping_pairs(partitions: Sequence[PartitionEntry]) -> tuple[tuple[PartitionEntry, PartitionEntry], ...]:
    """Neighbours by start whose areas overlap."""
    ordered_by_start = sorted(partitions, key=lambda partition: partition.start_scsi_blocks)
    pairs = []
    for current, following in pairwise(ordered_by_start):
        current_end = current.start_scsi_blocks + current.size_scsi_blocks
        if following.start_scsi_blocks < current_end:
            pairs.append((current, following))
    return tuple(pairs)


class _InvalidChainLink(Exception):
    pass


def _read_next_sector_offset(table_location: PartitionTableLocation, next_track: int, next_sector: int) -> int | None:
    """Resolve a track/sector link of the partition table.

    The partition table is a disk image with one track (track 1) and 32
    zero-based sectors starting at the table position. ``00 FF`` ends the
    chain; every other link outside track 1 / sectors 0-31 is invalid.
    """
    if next_track == 0 and next_sector == 0xFF:
        return None
    if next_track != PARTITION_TABLE_TRACK or not 0 <= next_sector < PARTITION_TABLE_SECTOR_COUNT:
        raise _InvalidChainLink
    return table_location.table_byte_offset + cmd_sectors_to_bytes(next_sector)


def read_partition_table(
    path: str | Path,
    cmd_hd_start_bytes: int,
    available_end_bytes: int | None = None,
) -> PartitionTableResult:
    """Read the CMD partition table of a DHD file.

    ``available_end_bytes`` is the end of the block space backed by files
    (Spec 012: the last LUN file); it defaults to the size of this file and
    is the reference for ``extends_beyond_file_end``. Spec 028: the hints of
    log and graphic come from ``disk_set.partition_placements`` instead.
    """
    from cmd_partitionscout.partition_model import PartitionTableResult

    location = find_partition_table_location(path, cmd_hd_start_bytes)
    if location is None:
        return PartitionTableResult(status="invalid_location")

    file_path = Path(path)
    sectors: list[PartitionTableSector] = []
    next_sector_offset: int | None = location.table_byte_offset

    def stopped(status: str, offset: int | None) -> PartitionTableResult:
        # Spec 017: keep what was read so far and where reading stopped.
        return PartitionTableResult(
            status=status, location=location, sectors=tuple(sectors), stop_offset=offset
        )

    try:
        file_size = file_path.stat().st_size
        space_end = file_size if available_end_bytes is None else max(0, available_end_bytes)  # pragma: no mutate (equivalent: partition ends are multiples of 512, so a floor of 0 or 1 compares alike)
        valid_partitions: list[PartitionEntry] = []
        deleted_entries: list[DeletedEntry] = []
        id_generator = PartitionIdGenerator()
        visited_sector_offsets: set[int] = set()

        with file_path.open("rb") as disk_file:
            while next_sector_offset is not None:
                if next_sector_offset in visited_sector_offsets:
                    return stopped("invalid_chain", next_sector_offset)
                visited_sector_offsets.add(next_sector_offset)

                # A sector reaching past the end of the file is read short.
                disk_file.seek(next_sector_offset)
                sector_data = disk_file.read(256)
                if len(sector_data) != 256:
                    return stopped("unexpected_end_of_file", next_sector_offset)

                next_track = sector_data[0]
                next_sector = sector_data[1]
                sectors.append(PartitionTableSector(
                    byte_offset=next_sector_offset,
                    raw_data=sector_data,
                    next_track=next_track,
                    next_sector=next_sector,
                ))

                sector_index = (next_sector_offset - location.table_byte_offset) // CMD_SECTOR_SIZE
                for entry_slot in range(PARTITION_TABLE_ENTRY_COUNT):
                    entry_offset = entry_slot * PARTITION_ENTRY_SIZE
                    raw_entry = sector_data[entry_offset:entry_offset + PARTITION_ENTRY_SIZE]

                    # Deleted entries leave all other entries in place, so the
                    # partition number is the slot position in the table.
                    partition_number = sector_index * PARTITION_TABLE_ENTRY_COUNT + entry_slot
                    kind = entry_decision(raw_entry, partition_number, location).kind
                    if kind == ENTRY_DELETED:
                        deleted_entries.append(DeletedEntry(
                            partition_number=partition_number,
                            partition_name=decode_petascii(raw_entry[NAME_BYTES]),
                            start_scsi_blocks=_big_endian(raw_entry[START_BYTES]),
                            size_scsi_blocks=_big_endian(raw_entry[SIZE_BYTES]),
                            byte_offset=next_sector_offset + entry_offset,
                            raw_data=raw_entry,
                        ))
                        continue
                    if kind != ENTRY_ACCEPTED:
                        continue

                    partition_type = raw_entry[2]
                    partition_name = decode_petascii(raw_entry[NAME_BYTES])
                    start_scsi_blocks = _big_endian(raw_entry[START_BYTES])
                    size_scsi_blocks = _big_endian(raw_entry[SIZE_BYTES])
                    is_system = partition_type == SYSTEM_PARTITION_TYPE

                    # Truncated images (e.g. written by emulators) omit unused
                    # blocks at the end. The table entry stays authoritative,
                    # so such partitions are kept and only reported.
                    end_bytes = scsi_blocks_to_bytes(start_scsi_blocks + size_scsi_blocks)
                    extends_beyond_file_end = end_bytes > space_end
                    if extends_beyond_file_end:
                        logger.warning(
                            "Partition %d reicht über das Dateiende hinaus "
                            "(Ende %d Bytes, Dateigröße %d Bytes)",
                            partition_number,
                            end_bytes,
                            space_end,
                        )

                    type_name = PARTITION_TYPES.get(partition_type, "Unbekannt")
                    partition = PartitionEntry(
                        partition_id=id_generator.create_id(),
                        order=len(valid_partitions),
                        partition_number=partition_number,
                        is_system_partition=is_system,
                        partition_type=partition_type,
                        partition_type_name=type_name,
                        partition_name=partition_name,
                        start_scsi_blocks=start_scsi_blocks,
                        size_scsi_blocks=size_scsi_blocks,
                        raw_data=raw_entry,
                        extends_beyond_file_end=extends_beyond_file_end,
                    )
                    valid_partitions.append(partition)

                try:
                    next_sector_offset = _read_next_sector_offset(location, next_track, next_sector)
                except _InvalidChainLink:
                    return stopped("invalid_chain", next_sector_offset)

        for current, following in overlapping_pairs(valid_partitions):
            logger.warning(
                "Überlappende Partitionen erkannt: Partition %s und Partition %s",
                current.partition_number,
                following.partition_number,
            )

        return PartitionTableResult(
            status="success",
            location=location,
            sectors=tuple(sectors),
            partitions=tuple(valid_partitions),
            deleted=tuple(deleted_entries),
        )
    except (OSError, ValueError):
        return stopped("invalid_table", next_sector_offset)
