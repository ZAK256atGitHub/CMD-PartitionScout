"""Steps 1-4 of the log: check the file, find the LUN files, lock, search the signature.

Follows project_file.py (OpenAttempt) and dhd_analysis.py (signature_candidates).
"""

from __future__ import annotations

from collections.abc import Sequence

from cmd_partitionscout.dhd_analysis import CmdHdSearchResult, signature_candidates
from cmd_partitionscout.disk_layout import format_size
from cmd_partitionscout.disk_set import (
    BLOCK_SIZE,
    DiskLayout,
    lun_suffix_letter,
)
from cmd_partitionscout.file_lock import LockResult
from cmd_partitionscout.project_file import OpenAttempt
from cmd_partitionscout.analysis_log.model import (
    ERROR,
    HINT,
    INFO,
    LogTarget,
    MAX_LUN,
    MAX_SCSI_ID,
    SIGNATURE_SEARCH_LIMIT,
    TARGET_DISK,
    TARGET_FIELD,
)
from cmd_partitionscout.analysis_log.drafts import (
    SIGNATURE_OFFSET,
    STEP_TITLES,
    StepDraft,
    cmd_offset,
    file_offset,
    join_values,
    plural,
)


# --- steps 1-3: opening ----------------------------------------------------

_LOCK_REASONS = {
    LockResult.ALREADY_LOCKED: "sie wird bereits von einem anderen Programm verwendet",
    LockResult.NOT_FOUND: "sie existiert nicht mehr",
    LockResult.ACCESS_DENIED: "es besteht kein Zugriff auf sie",
}


def step_check(attempt: OpenAttempt) -> StepDraft:
    path = attempt.resolved_path or attempt.selected_path
    step = StepDraft(STEP_TITLES[0], "")
    step.add(INFO, f"Gewählt wurde die Datei {path}.")
    if not attempt.extension_ok:
        suffix = attempt.selected_path.suffix or "(keine)"
        step.result = f"Die Endung {suffix} ist nicht .dhd; nur DHD-Dateien können geöffnet werden."
        step.severity = ERROR
        return step
    step.add(INFO, "Die Endung .dhd passt.")
    if attempt.exists is False:
        step.result = "Die Datei existiert nicht."
        step.severity = ERROR
        return step
    if attempt.is_file is False:
        step.result = "Unter diesem Namen liegt keine Datei, sondern zum Beispiel ein Ordner."
        step.severity = ERROR
        return step
    size = attempt.file_size_bytes or 0
    step.add(INFO, f"Die Datei ist vorhanden und {format_size(size)} groß.", f"{size} Byte")
    if attempt.already_open:
        step.add(INFO, "Diese Datei ist bereits geöffnet; sie wird neu ausgewertet.")
    step.result = f"Die Datei hat die Endung .dhd und ist {format_size(size)} groß."
    step.values = f"{size} Byte"
    return step


def _disk_index_by_key(layouts: Sequence[DiskLayout]) -> dict[tuple[int, int], int]:
    return {(layout.scsi_id, layout.lun): index for index, layout in enumerate(layouts)}


def step_search(attempt: OpenAttempt, layouts: Sequence[DiskLayout] = ()) -> StepDraft:
    files = attempt.found_files
    index_by_key = _disk_index_by_key(layouts)
    path = attempt.resolved_path or attempt.selected_path
    letter = lun_suffix_letter(path)
    others = max(0, len(files) - 1)
    if attempt.already_open:
        result = ("Die Datei ist bereits geöffnet; die beim ersten Öffnen gefundenen Dateien "
                  f"werden weiterverwendet ({plural(len(files), 'Datei', 'Dateien')}).")
    elif others:
        result = (f"Neben der DHD-Datei wurden {plural(others, 'weitere Datei', 'weitere Dateien')} "
                  f"gefunden; zusammen sind es {plural(len(files), 'Datenträger', 'Datenträger')}.")
    else:
        result = "Es wurden keine weiteren Dateien gefunden; die DHD-Datei ist der einzige Datenträger."
    step = StepDraft(STEP_TITLES[1], result)
    step.add(INFO, (
        f"Weitere Datenträger liegen als Dateien mit gleichem Namen und der Endung "
        f".{letter}<ID><LUN> daneben (zum Beispiel {path.stem}.{letter}01 für ID 0 / LUN 1); "
        f"die DHD-Datei selbst ist ID 0 / LUN 0."
    ))
    for item in files:
        index = index_by_key.get((item.scsi_id, item.lun))
        step.add(
            INFO,
            f"{item.path.name}: ID {item.scsi_id} / LUN {item.lun}, {format_size(item.size_bytes)}.",
            f"{item.size_bytes} Byte",
            None if index is None else LogTarget(TARGET_DISK, index),
        )
    if not attempt.already_open:
        step.add(INFO, (
            f"Alle übrigen möglichen Namen (ID 0–{MAX_SCSI_ID}, LUN 0–{MAX_LUN}) wurden geprüft; "
            f"zu ihnen gibt es keine Datei."
        ))
    return step


def step_lock(attempt: OpenAttempt) -> StepDraft:
    step = StepDraft(STEP_TITLES[2], "")
    if attempt.already_open:
        step.result = "Die Dateien sind bereits gesperrt; es wird nichts neu gesperrt."
        for item in attempt.found_files:
            step.add(INFO, f"{item.path.name} ist bereits gesperrt.")
        return step
    for path in attempt.locked_files:
        step.add(INFO, f"{path.name} wurde gesperrt.")
    if attempt.result == LockResult.SUCCESS:
        count = len(attempt.locked_files)
        subject = "Die Datei wurde" if count == 1 else f"Alle {count} Dateien wurden"
        step.result = f"{subject} gesperrt, damit kein anderes Programm sie gleichzeitig verändert."
        return step
    name = attempt.failed_path.name if attempt.failed_path is not None else "?"
    reason = _LOCK_REASONS.get(attempt.result, "sie kann nicht geöffnet werden")
    step.add(ERROR, f"{name} konnte nicht gesperrt werden: {reason}.")
    if attempt.locked_files:
        step.add(INFO, "Die Sperren wurden wieder freigegeben; die Datei wurde nicht geöffnet.")
    step.result = f"Die Datei {name} konnte nicht gesperrt werden; das Öffnen wurde abgebrochen."
    step.severity = ERROR
    return step


# --- step 4: signature -----------------------------------------------------

def step_signature(attempt: OpenAttempt, result: CmdHdSearchResult | None) -> StepDraft:
    # X of the hit; None without a signature.
    hit_x = None
    if result is not None and result.signature_offset_bytes is not None:
        hit_x = result.x_blocks or 0
    all_candidates = signature_candidates(attempt.file_size_bytes or 0)
    # Spec 026: positions before the hit are listed as before, positions
    # behind it are summarized after the hit (research D5).
    behind: tuple[int, ...] = ()
    if hit_x is None:
        candidates = failures = all_candidates
    else:
        candidates = tuple(x for x in all_candidates if x <= hit_x)
        behind = tuple(x for x in all_candidates if x > hit_x)
        failures = candidates[:-1]
    step = StepDraft(STEP_TITLES[3], "", values="X·$200 + $05F0")
    step.add(INFO, (
        "Die CMD-HD kann alle 128 Blöcke beginnen. An jeder dieser Stellen X wird geprüft, "
        "ob 1520 Byte dahinter die Signatur steht."
    ))
    if len(failures) <= SIGNATURE_SEARCH_LIMIT:
        for failed_x in failures:
            step.add(
                INFO,
                f"Stelle X = {failed_x}: keine Signatur.",
                file_offset(failed_x * BLOCK_SIZE + SIGNATURE_OFFSET),
            )
    else:
        first, last = failures[0], failures[-1]
        step.add(
            INFO,
            f"Stellen X = {first} bis X = {last} ({len(failures)} Stellen) geprüft – keine Signatur.",
            f"{file_offset(first * BLOCK_SIZE + SIGNATURE_OFFSET)} – "
            f"{file_offset(last * BLOCK_SIZE + SIGNATURE_OFFSET)}",
        )
    if result is not None and result.signature_offset_bytes is not None and hit_x is not None:
        position = f"{(result.relative_position or 0) * 100:.1f}".replace(".", ",")
        step.add(
            INFO,
            f"Stelle X = {hit_x}: Signatur gefunden. Die CMD-HD beginnt bei Block {hit_x}.",
            join_values(file_offset(result.signature_offset_bytes), cmd_offset(SIGNATURE_OFFSET)),
            LogTarget(TARGET_FIELD, SIGNATURE_OFFSET),
        )
        further = result.further_x_blocks
        for further_x in further:
            step.add(
                HINT,
                f"Stelle X = {further_x}: weitere Signatur. HD-DOS benutzt sie nicht, "
                f"es nimmt die erste ab X = {all_candidates[0]}.",
                file_offset(further_x * BLOCK_SIZE + SIGNATURE_OFFSET),
            )
        if behind:
            if len(behind) == 1:
                checked = f"Stelle X = {behind[0]} hinter dem Treffer geprüft"
            else:
                checked = (f"Stellen X = {behind[0]} bis X = {behind[-1]} ({len(behind)} Stellen) "
                           "hinter dem Treffer geprüft")
            if not further:
                outcome = "keine weitere Signatur."
            elif len(further) == 1:
                outcome = "außer der genannten keine weitere Signatur."
            else:
                outcome = "außer den genannten keine weitere Signatur."
            step.add(
                INFO,
                f"{checked} – {outcome}",
                f"{file_offset(behind[0] * BLOCK_SIZE + SIGNATURE_OFFSET)} – "
                f"{file_offset(behind[-1] * BLOCK_SIZE + SIGNATURE_OFFSET)}" if len(behind) > 1
                else file_offset(behind[0] * BLOCK_SIZE + SIGNATURE_OFFSET),
            )
        step.result = (f"Die Signatur wurde bei X = {hit_x} gefunden "
                       f"(bei {position} % der Datei); die CMD-HD beginnt bei Block {hit_x}.")
        if further:
            step.result = (step.result[:-1] + "; dahinter "
                           + plural(len(further), "weitere Signatur", "weitere Signaturen")
                           + ", die HD-DOS nicht benutzt.")
        return step
    step.severity = ERROR
    step.result = (
        f"Die Signatur wurde an keiner der {plural(len(candidates), 'Stelle', 'Stellen')} gefunden. "
        "Ohne Signatur können Konfigurationsblock, Laufwerkstabelle und Partitionstabelle nicht "
        "gelesen werden; deshalb entfallen die Schritte 5 bis 7 und 9."
    )
    return step
