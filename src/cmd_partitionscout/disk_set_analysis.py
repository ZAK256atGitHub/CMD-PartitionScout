"""Evaluation of an opened disk set without Qt.

This is the one place that fixes the order of the evaluation steps. The main
window, the test data generator (``tools/vice_testdata/evaluate.py``) and the
tests all use ``analyse_disk_set``, so they cannot drift apart.

Spec 017: the analysis log describes exactly these steps. A change of the
evaluation here must be reflected in ``analysis_log.py`` (see CLAUDE.md).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from collections.abc import Sequence

from cmd_partitionscout.analysis_log import AnalysisLog, build_open_log
from cmd_partitionscout.dev_block import DevBlock, parse_dev_block, read_config_block
from cmd_partitionscout.dhd_analysis import CmdHdSearchResult, find_cmd_hd_signature
from cmd_partitionscout.disk_set import (
    BLOCK_SIZE,
    DiskLayout,
    DriveMap,
    LunFile,
    PartitionPart,
    PlacementReason,
    available_end_blocks,
    build_disk_layouts,
    partition_placements,
    read_drive_map,
    split_partitions,
)
from cmd_partitionscout.partition_model import DeletedEntry, PartitionEntry, PartitionTableResult
from cmd_partitionscout.partition_table import read_partition_table
from cmd_partitionscout.project_file import OpenAttempt


@dataclass(frozen=True)
class DiskSetAnalysis:
    """All results of the evaluation, as the views and the analysis log use them."""

    cmd_hd_result: CmdHdSearchResult
    # Only set if the CMD HD signature was found.
    dev_block: DevBlock | None
    drive_map: DriveMap | None
    partition_table_result: PartitionTableResult | None
    layouts: tuple[DiskLayout, ...]
    parts_by_disk: dict[int, tuple[PartitionPart, ...]]
    # Spec 028: reasons per partition id for parts without matching data.
    placements: dict[int, tuple[PlacementReason, ...]]

    @property
    def has_partition_table(self) -> bool:
        result = self.partition_table_result
        return result is not None and result.status == "success"

    @property
    def partitions(self) -> tuple[PartitionEntry, ...]:
        """Partitions of a valid table, otherwise empty."""
        result = self.partition_table_result
        if result is None or result.status != "success":
            return ()
        return result.partitions

    @property
    def deleted(self) -> tuple[DeletedEntry, ...]:
        """Spec 029: remnants of deleted partitions of a valid table, otherwise empty."""
        result = self.partition_table_result
        if result is None or result.status != "success":
            return ()
        return result.deleted

    def open_log(self, attempt: OpenAttempt, opened_at: datetime) -> AnalysisLog:
        """Spec 017: the analysis log, built from the same objects as the views (research R1)."""
        return build_open_log(
            attempt,
            self.cmd_hd_result,
            self.dev_block,
            self.drive_map,
            self.partition_table_result,
            self.layouts,
            self.parts_by_disk,
            opened_at,
        )


def analyse_disk_set(current_file: Path, files: Sequence[LunFile]) -> DiskSetAnalysis:
    """Evaluate the DHD file ``current_file`` together with its LUN files ``files``."""
    cmd_hd_result = find_cmd_hd_signature(current_file)
    dev_block = None
    drive_map = None
    partition_table_result = None
    if cmd_hd_result.signature_offset_bytes is not None:
        partition_start = (cmd_hd_result.x_blocks or 0) * BLOCK_SIZE
        config_block = read_config_block(current_file, partition_start)
        dev_block = parse_dev_block(config_block) if config_block is not None else None
        drive_map = read_drive_map(current_file, partition_start)
        # The table may only reach as far as the files go (Spec 013).
        space_layouts = build_disk_layouts(files, drive_map)
        partition_table_result = read_partition_table(
            current_file,
            partition_start,
            available_end_bytes=available_end_blocks(space_layouts) * BLOCK_SIZE,
        )
    partitions: tuple[PartitionEntry, ...] = ()
    if partition_table_result is not None and partition_table_result.status == "success":
        partitions = partition_table_result.partitions
    # Spec 026: further signatures become a note on the DHD file.
    layouts = build_disk_layouts(files, drive_map, partitions, cmd_hd_result.further_x_blocks)
    parts_by_disk = split_partitions(layouts, partitions)
    placements = partition_placements(layouts, parts_by_disk)
    return DiskSetAnalysis(
        cmd_hd_result=cmd_hd_result,
        dev_block=dev_block,
        drive_map=drive_map,
        partition_table_result=partition_table_result,
        layouts=layouts,
        parts_by_disk=parts_by_disk,
        placements=placements,
    )
