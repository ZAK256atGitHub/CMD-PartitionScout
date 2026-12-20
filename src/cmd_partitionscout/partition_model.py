from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class PartitionTableLocation:
    cmd_hd_start_bytes: int
    table_sector_offset: int
    table_byte_offset: int


@dataclass(frozen=True)
class PartitionTableSector:
    byte_offset: int
    raw_data: bytes
    next_track: int
    next_sector: int


@dataclass(frozen=True)
class PartitionEntry:
    partition_id: int
    order: int
    partition_number: int
    is_system_partition: bool
    partition_type: int
    partition_type_name: str
    partition_name: str
    start_scsi_blocks: int
    size_scsi_blocks: int
    raw_data: bytes
    # True when start + size reaches past the physical end of a truncated image.
    extends_beyond_file_end: bool = False


@dataclass(frozen=True)
class DeletedEntry:
    """Remnant of a deleted partition (Spec 029).

    HD-Tools deletes a partition by setting only its type byte to $00; name,
    start and size stay in the table. A remnant is not a partition: it has no
    partition ID and takes part in no overlap, placement or count.
    """

    partition_number: int
    partition_name: str
    start_scsi_blocks: int
    size_scsi_blocks: int
    byte_offset: int
    raw_data: bytes


@dataclass(frozen=True)
class PartitionTableResult:
    status: str
    location: PartitionTableLocation | None = None
    sectors: tuple[PartitionTableSector, ...] = field(default_factory=tuple)
    partitions: tuple[PartitionEntry, ...] = field(default_factory=tuple)
    # Spec 017: file offset of the sector or link where reading stopped.
    stop_offset: int | None = None
    # Spec 029: remnants of deleted partitions, by number; empty unless success.
    deleted: tuple[DeletedEntry, ...] = field(default_factory=tuple)


class PartitionIdGenerator:
    def __init__(self) -> None:
        self._next_id = 1

    def create_id(self) -> int:
        partition_id = self._next_id
        self._next_id += 1
        return partition_id
