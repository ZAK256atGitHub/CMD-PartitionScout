"""Steps 8-10 of the log: arrange the disks, assign the partitions, result.

Follows disk_set.py.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from cmd_partitionscout.disk_set import (
    FILE_MISSING,
    DiskLayout,
    PartitionPart,
    build_disk_segments,
)
from cmd_partitionscout.analysis_log.model import ERROR, HINT, INFO, LogTarget, TARGET_DISK, TARGET_PARTITION
from cmd_partitionscout.analysis_log.drafts import STEP_TITLES, StepDraft, blocks_text, deleted_count, plural


# --- step 8: layout --------------------------------------------------------

def _note_severity(note) -> str:
    if note.kind == FILE_MISSING:
        return ERROR
    return HINT if note.warning else INFO


def _layout_reasons(layout: DiskLayout) -> list[str]:
    reasons = []
    if layout.in_drive_map:
        reasons.append("Die Position stammt aus der Laufwerkstabelle.")
    elif (layout.scsi_id, layout.lun) == (0, 0):
        reasons.append("Die DHD-Datei beginnt immer bei Block 0.")
    else:
        reasons.append("Der Datenträger steht nicht in der Laufwerkstabelle und wurde lückenlos "
                       "hinter den übrigen angeordnet.")
    if layout.gap_tolerated:
        reasons.append("1 Block Lücke hinter der Datei wird toleriert.")
    own = layout.range_blocks
    if layout.is_last and layout.display_blocks > max(layout.file_blocks, own or 0):
        reasons.append("Die Anzeige wurde bis zum Ende der letzten Partition verlängert.")
    return reasons


def _unstored_reason(layout: DiskLayout, index: int, parts: Sequence[PartitionPart]) -> str | None:
    """Spec 025 (Befund B1a): the graphic shows a "not stored" area for this disk.

    Uses the same segments as the graphic (``MainWindow._show_disk_set``), so log
    and graphic cannot disagree. Info only: truncated images are normal (Spec 013).
    """
    if layout.missing:
        return None
    segments = build_disk_segments(layout, index, parts)
    if not any(segment.is_unstored or segment.unstored_from_blocks is not None for segment in segments):
        return None
    return (f"Die Datei enthält nur {blocks_text(layout.file_blocks)}; dahinter ist der Bereich "
            f"nicht gespeichert und erscheint in der Grafik grau.")


def step_layout(layouts: Sequence[DiskLayout],
                 parts_by_disk: Mapping[int, Sequence[PartitionPart]] | None = None) -> StepDraft:
    step = StepDraft(
        STEP_TITLES[7],
        f"{plural(len(layouts), 'Datenträger wurde', 'Datenträger wurden')} im gemeinsamen "
        f"Blockbereich der CMD-HD angeordnet.",
    )
    for index, layout in enumerate(layouts):
        end = "offen" if layout.owned_end_block is None else f"Block {layout.owned_end_block}"
        text = (
            f"Datenträger {index} ({layout.file_name}, ID {layout.scsi_id} / LUN {layout.lun}): "
            f"Start bei Block {layout.start_block}, eigener Bereich bis {end}, angezeigt mit "
            f"{blocks_text(layout.display_blocks)}. " + " ".join(_layout_reasons(layout))
        )
        unstored = _unstored_reason(layout, index, (parts_by_disk or {}).get(index, ()))
        if unstored:
            text += " " + unstored
        target = LogTarget(TARGET_DISK, index)
        step.add(INFO, text, f"Block {layout.start_block}", target)
        for note in layout.notes:
            step.add(_note_severity(note), f"Datenträger {index}: {note.detail}", target=target)
    return step


# --- step 9: partitions per disk -------------------------------------------

def step_assign(parts_by_disk: Mapping[int, Sequence[PartitionPart]], partition_count: int) -> StepDraft:
    step = StepDraft(STEP_TITLES[8], "")
    spread = {}
    for index in sorted(parts_by_disk):
        parts = parts_by_disk[index]
        if parts:
            step.add(INFO, f"Datenträger {index}: {plural(len(parts), 'Partition bzw. Teil', 'Partitionen bzw. Teile')}.",
                     target=LogTarget(TARGET_DISK, index))
        for part in parts:
            if part.part_count > 1:
                spread[part.partition.partition_id] = part
    for part in spread.values():
        disks = ", ".join(str(number) for number in part.disk_numbers)
        step.add(
            INFO,
            f"Partition {part.partition.partition_number} „{part.partition.partition_name}“ "
            f"verteilt sich auf {part.part_count} Datenträger ({disks}).",
            target=LogTarget(TARGET_PARTITION, part.partition.partition_id),
        )
    step.result = (f"{plural(partition_count, 'Partition', 'Partitionen')} zugeordnet; "
                   f"{len(spread)} davon verteilen sich auf mehrere Datenträger.")
    return step


# --- step 10: result -------------------------------------------------------

def step_result(drafts: Sequence[StepDraft], disks: int, partitions: int, has_table: bool,
                 has_config: bool, deleted: int = 0) -> StepDraft:
    hints = sum(entry.severity == HINT for draft in drafts for entry in draft.entries)
    hints += sum(draft.severity == HINT for draft in drafts)
    errors = sum(entry.severity == ERROR for draft in drafts for entry in draft.entries)
    errors += sum(draft.severity == ERROR for draft in drafts)
    step = StepDraft(
        STEP_TITLES[9],
        f"Angezeigt werden {plural(disks, 'Datenträger', 'Datenträger')} und "
        f"{plural(partitions, 'Partition', 'Partitionen')}; "
        f"{plural(hints, 'Hinweis', 'Hinweise')} und {plural(errors, 'Fehler', 'Fehler')}.",
    )
    # Spec 029 (analysis G1): the same number of rows the table shows.
    rows = plural(partitions, 'Partition', 'Partitionen')
    if deleted:
        rows += f" und {deleted_count(deleted)}"
    step.add(INFO, "Reiter „Partitionen“: " + (
        f"{rows} in der Tabelle." if has_table
        else "leer, weil keine gültige Partitionstabelle gefunden wurde."))
    step.add(INFO, "Reiter „DevBlock“: " + (
        "Felder, Laufwerksliste und Hex-Dump des Konfigurationsblocks." if has_config
        else "Hinweis, dass kein Konfigurationsblock gefunden wurde."))
    step.add(INFO, f"Grafik: {plural(disks, 'Zeile', 'Zeilen')}, eine je Datenträger.")
    return step
