"""Whole log of one opening attempt (contracts/analysis-log.md).

The order of the steps follows analyse_disk_set in disk_set_analysis.py.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from collections.abc import Mapping, Sequence

from cmd_partitionscout.dev_block import DevBlock
from cmd_partitionscout.dhd_analysis import CmdHdSearchResult
from cmd_partitionscout.disk_set import (
    BLOCK_SIZE,
    DiskLayout,
    DriveMap,
    PartitionPart,
    partition_placements,
)
from cmd_partitionscout.partition_model import PartitionTableResult
from cmd_partitionscout.project_file import OpenAttempt
from cmd_partitionscout.analysis_log.model import AnalysisLog, ERROR, INFO
from cmd_partitionscout.analysis_log.drafts import STEP_TITLES, StepDraft, finish, skipped_step
from cmd_partitionscout.analysis_log.steps_open import step_check, step_lock, step_search, step_signature
from cmd_partitionscout.analysis_log.steps_config import step_config, step_drive_map
from cmd_partitionscout.analysis_log.steps_partitions import step_partition_table
from cmd_partitionscout.analysis_log.steps_layout import step_assign, step_layout, step_result


# --- public API ------------------------------------------------------------

def build_open_log(
    attempt: OpenAttempt,
    cmd_hd_result: CmdHdSearchResult | None,
    dev_block: DevBlock | None,
    drive_map: DriveMap | None,
    partition_table_result: PartitionTableResult | None,
    layouts: Sequence[DiskLayout],
    parts_by_disk: Mapping[int, Sequence[PartitionPart]],
    opened_at: datetime,
) -> AnalysisLog:
    """Log of a successful opening (contracts/analysis-log.md)."""
    drafts = [
        step_check(attempt),
        step_search(attempt, layouts),
        step_lock(attempt),
        step_signature(attempt, cmd_hd_result),
    ]
    # The search result if it found a signature, otherwise None.
    hit = cmd_hd_result if cmd_hd_result is not None and cmd_hd_result.signature_offset_bytes is not None else None
    no_signature = "Ohne CMD-HD-Signatur gibt es keinen Konfigurationsblock."
    if hit is None:
        drafts.append(skipped_step(STEP_TITLES[4], no_signature))
        drafts.append(skipped_step(STEP_TITLES[5], no_signature + " Die Dateien werden ohne "
                                                "Laufwerkstabelle angeordnet."))
        drafts.append(skipped_step(STEP_TITLES[6], no_signature + " Es werden keine Partitionen angezeigt."))
    else:
        cmd_hd_start = (hit.x_blocks or 0) * BLOCK_SIZE
        if dev_block is None:
            reason = "Der Konfigurationsblock konnte nicht gelesen werden."
            drafts.append(skipped_step(STEP_TITLES[4], reason))
            drafts.append(skipped_step(STEP_TITLES[5], reason))
        else:
            drafts.append(step_config(dev_block, cmd_hd_start))
            drafts.append(step_drive_map(dev_block, drive_map))
        if partition_table_result is None:
            drafts.append(skipped_step(STEP_TITLES[6], "Die Partitionstabelle wurde nicht gelesen."))
        else:
            # Spec 028: reasons from the same segments as the graphic (research R7).
            placements = partition_placements(layouts, parts_by_disk)
            drafts.append(step_partition_table(partition_table_result, dev_block, placements))
    drafts.append(step_layout(layouts, parts_by_disk))
    # The partition table if it was read successfully, otherwise None.
    table = (partition_table_result
             if partition_table_result is not None and partition_table_result.status == "success" else None)
    has_table = table is not None
    partitions = len(table.partitions) if table is not None else 0
    if hit is None:
        drafts.append(skipped_step(STEP_TITLES[8], no_signature + " Ohne Partitionstabelle gibt es "
                                                "nichts zuzuordnen."))
    elif not has_table:
        drafts.append(skipped_step(STEP_TITLES[8], "Es wurde keine gültige Partitionstabelle gelesen."))
    else:
        drafts.append(step_assign(parts_by_disk, partitions))
    deleted = len(table.deleted) if table is not None else 0
    drafts.append(step_result(drafts, len(layouts), partitions, has_table, dev_block is not None, deleted))
    path = attempt.resolved_path or attempt.selected_path
    return AnalysisLog(path.name, path, opened_at, True, finish(drafts))


def build_failed_open_log(
    attempt: OpenAttempt,
    error_message: str,
    still_open: Path | None,
    opened_at: datetime,
) -> AnalysisLog:
    """Log of a failed opening: the steps up to the abort (contracts/analysis-log.md)."""
    drafts = [step_check(attempt)]
    if attempt.found_files:
        drafts.append(step_search(attempt))
        drafts.append(step_lock(attempt))
    abort = StepDraft("Öffnen abgebrochen", error_message, severity=ERROR)
    if still_open is not None:
        abort.add(INFO, f"Weiterhin wird {still_open.name} angezeigt.")
    else:
        abort.add(INFO, "Es ist keine Datei geöffnet.")
    drafts.append(abort)
    path = attempt.resolved_path or attempt.selected_path
    return AnalysisLog(path.name, path, opened_at, False, finish(drafts))
