"""Evaluation of a DHD image without Qt and without locks (Spec 021, research R10).

The evaluation itself comes from ``analyse_disk_set``, exactly as in the
application; here the result is only made comparable.

The result ``Evaluation`` holds no paths and no time stamps, so that two
versions of the same image (raw and scrubbed) in different folders can be
compared. Runs with Python 3.10.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from cmd_partitionscout.dhd_analysis import BLOCK_SIZE
from cmd_partitionscout.disk_set_analysis import analyse_disk_set
from cmd_partitionscout.file_lock import LockResult
from cmd_partitionscout.project_file import ProjectFileManager

CONFIG_BLOCK_START = 0x400
CONFIG_BLOCK_END = 0x600
_OPENED_AT = datetime(2000, 1, 1)


class _NoLock:
    def release(self) -> None:
        pass


class _NoLockBackend:
    """Lock backend that locks nothing: the tool only reads."""

    def acquire(self, path: Path):
        return LockResult.SUCCESS, _NoLock()


@dataclass(frozen=True)
class Evaluation:
    """Comparable result of the evaluation (data-model.md ``Evaluation``)."""

    x_blocks: int | None
    config_fields: tuple[tuple[str, str], ...]
    slots: tuple[tuple[int, int, str, int], ...]
    partition_status: str | None
    partitions: tuple[tuple[int, str, str, int, int, bool], ...]
    disks: tuple[tuple[str, int, int, int, int, tuple[str, ...]], ...]
    log_entries: tuple[tuple[str, str, str], ...]
    table_sector_offsets: tuple[int, ...]
    system_partition_end: int | None
    # Spec 026: further signatures behind the chosen one (research D4, D6).
    further_x_blocks: tuple[int, ...] = ()

    @property
    def config_block_range(self) -> tuple[int, int] | None:
        """Byte range of the configuration block in the file."""
        if self.x_blocks is None:
            return None
        base = self.x_blocks * BLOCK_SIZE
        return base + CONFIG_BLOCK_START, base + CONFIG_BLOCK_END

    def hint_texts(self) -> tuple[str, ...]:
        return tuple(text for severity, text, _ in self.log_entries if severity == "hint")

    def error_texts(self) -> tuple[str, ...]:
        return tuple(text for severity, text, _ in self.log_entries if severity == "error")


def _neutral(text: str, directory: str) -> str:
    return text.replace(directory, "<Ordner>") if directory else text


def evaluate(dhd_path: str | Path) -> Evaluation:
    """Evaluate ``dhd_path`` like the application (without Qt, without locks)."""
    path = Path(dhd_path).resolve()
    manager = ProjectFileManager(_NoLockBackend())
    if manager.open(path) != LockResult.SUCCESS:
        raise OSError(f"Datei kann nicht geöffnet werden: {path}")
    try:
        assert manager.current_file is not None and manager.last_attempt is not None
        analysis = analyse_disk_set(manager.current_file, manager.current_files)
        log = analysis.open_log(manager.last_attempt, _OPENED_AT)
    finally:
        manager.close()
    cmd = analysis.cmd_hd_result
    dev_block = analysis.dev_block
    table = analysis.partition_table_result
    partitions = analysis.partitions
    layouts = analysis.layouts

    directory = str(path.parent)
    log_entries = []
    for step in log.steps:
        log_entries.append((step.own_severity, _neutral(step.result, directory), _neutral(step.values, directory)))
        for entry in step.entries:
            log_entries.append((entry.severity, _neutral(entry.text, directory), _neutral(entry.values, directory)))

    config_fields: tuple[tuple[str, str], ...] = ()
    slots: tuple[tuple[int, int, str, int], ...] = ()
    if dev_block is not None:
        fields = list(dev_block.fields)
        for os_entry in dev_block.os_entries:
            fields.extend(os_entry.fields)
        config_fields = tuple((f"{field.group}/{field.name}", field.value_text) for field in fields)
        slots = tuple((slot.slot, slot.raw_byte, slot.status, slot.start_block) for slot in dev_block.slots)

    system_end = None
    for partition in partitions:
        if partition.is_system_partition:
            system_end = (partition.start_scsi_blocks + partition.size_scsi_blocks) * BLOCK_SIZE

    return Evaluation(
        x_blocks=cmd.x_blocks if cmd.signature_offset_bytes is not None else None,
        config_fields=config_fields,
        slots=slots,
        partition_status=table.status if table is not None else None,
        partitions=tuple(
            (
                p.partition_number,
                p.partition_name,
                p.partition_type_name,
                p.start_scsi_blocks,
                p.size_scsi_blocks,
                p.extends_beyond_file_end,
            )
            for p in partitions
        ),
        disks=tuple(
            (
                layout.file_name,
                layout.scsi_id,
                layout.lun,
                layout.start_block,
                layout.display_blocks,
                tuple(note.short for note in layout.notes),
            )
            for layout in layouts
        ),
        log_entries=tuple(log_entries),
        table_sector_offsets=tuple(sector.byte_offset for sector in table.sectors) if table is not None else (),
        system_partition_end=system_end,
        further_x_blocks=cmd.further_x_blocks,
    )
