"""Steps 5-6 of the log: configuration block and drive map.

Follows dev_block.py.
"""

from __future__ import annotations

from cmd_partitionscout.dev_block import (
    DRIVE_MAP_OFFSET,
    RESERVED_NONZERO,
    SLOT_BEHIND_END,
    SLOT_DUPLICATE,
    SLOT_END_BEFORE_START,
    SLOT_END_MARKER,
    SLOT_INVALID,
    SLOT_NO_END_MARKER,
    DevBlock,
)
from cmd_partitionscout.disk_set import DriveMap
from cmd_partitionscout.analysis_log.model import (
    ERROR,
    HINT,
    INFO,
    LogTarget,
    MAX_LUN,
    MAX_SCSI_ID,
    TARGET_FIELD,
    TARGET_SLOT,
)
from cmd_partitionscout.analysis_log.drafts import (
    SIGNATURE_OFFSET,
    STEP_TITLES,
    StepDraft,
    cmd_offset,
    config_field,
    file_offset,
    join_values,
    plural,
    raw_text,
)


# --- step 5: configuration block -------------------------------------------


def step_config(dev_block: DevBlock, cmd_hd_start: int) -> StepDraft:
    step = StepDraft(
        STEP_TITLES[4],
        "Der Konfigurationsblock (512 Byte) wurde gelesen und ausgewertet.",
        join_values(cmd_offset(0x400, 0x200), file_offset(cmd_hd_start + 0x400)),
    )
    for entry in dev_block.os_entries:
        if entry.empty:
            step.add(INFO, f"{entry.title}: Der Eintrag ist leer.", cmd_offset(entry.base, 0x40),
                     LogTarget(TARGET_FIELD, entry.base))
            continue
        version = next(item for item in entry.fields if item.name == "Version")
        date = next(item for item in entry.fields if item.name == "Datum")
        step.add(
            INFO,
            f"{entry.title}: Version {version.value_text.strip() or '–'}, "
            f"Datum {date.value_text.strip() or '–'}.",
            cmd_offset(version.offset, 16),
            LogTarget(TARGET_FIELD, version.offset),
        )
    for offset, sentence in (
        (0x5E1, "Die Standard-Geräteadresse ist {value}."),
        (0x5E2, "Die Standardpartition ist {value}."),
    ):
        item = config_field(dev_block, offset)
        if item is not None:
            step.add(INFO, sentence.format(value=item.value_text),
                     join_values(cmd_offset(offset), raw_text(item.raw)),
                     LogTarget(TARGET_FIELD, offset))
    table = config_field(dev_block, 0x5E6)
    if table is not None:
        sectors = int.from_bytes(table.raw, "big")
        step.add(
            INFO,
            f"Die Partitionstabelle liegt laut Konfigurationsblock {sectors} Sektoren "
            f"(je 256 Byte) hinter dem Beginn der CMD-HD.",
            join_values(cmd_offset(0x5E6, 2), raw_text(table.raw)),
            LogTarget(TARGET_FIELD, 0x5E6),
        )
    reserved = config_field(dev_block, 0x5E8)
    if reserved is not None and reserved.state == RESERVED_NONZERO:
        step.add(
            HINT,
            "Die eigentlich leeren (reservierten) Bytes enthalten Werte ungleich null.",
            join_values(cmd_offset(0x5E8, 8), raw_text(reserved.raw)),
            LogTarget(TARGET_FIELD, 0x5E8),
        )
    step.add(
        INFO if dev_block.signature_ok else ERROR,
        "Die Signatur ist gültig." if dev_block.signature_ok else "Die Signatur ist ungültig.",
        cmd_offset(SIGNATURE_OFFSET, 16),
        LogTarget(TARGET_FIELD, SIGNATURE_OFFSET),
    )
    return step


# --- step 6: drive map -----------------------------------------------------

def _slot_sentence(slot) -> tuple[str, str]:
    address = f"ID {slot.scsi_id} / LUN {slot.lun}"
    if slot.status == SLOT_BEHIND_END:
        return INFO, f"Slot {slot.slot}: hinter der Endmarke – ignoriert."
    if slot.status == SLOT_END_MARKER:
        return INFO, (f"Slot {slot.slot}: Endmarke – die Laufwerkstabelle endet hier; "
                      f"das Tabellenende liegt bei Block {slot.start_block}.")
    if slot.status == SLOT_NO_END_MARKER:
        return ERROR, (f"Slot {slot.slot}: Die Laufwerkstabelle enthält keine Endmarke; "
                       f"das Ende des letzten Datenträgers ist unbekannt.")
    if slot.status == SLOT_INVALID:
        return ERROR, (f"Slot {slot.slot}: ungültige ID/LUN ({address}; erlaubt sind "
                       f"ID 0–{MAX_SCSI_ID} und LUN 0–{MAX_LUN}) – ignoriert.")
    if slot.status == SLOT_DUPLICATE:
        return ERROR, (f"Slot {slot.slot}: {address} steht bereits in Slot {slot.duplicate_of} – "
                       f"doppelt, ignoriert.")
    if slot.status == SLOT_END_BEFORE_START:
        return ERROR, (f"Slot {slot.slot}: {address}, Start bei Block {slot.start_block} – "
                       f"Ende vor Start: Der folgende Slot beginnt nicht hinter diesem.")
    return INFO, f"Slot {slot.slot}: {address}, Start bei Block {slot.start_block} – übernommen."


def step_drive_map(dev_block: DevBlock, drive_map: DriveMap | None) -> StepDraft:
    count = dev_block.device_count
    end = drive_map.end_block if drive_map is not None else dev_block.table_end_block
    if dev_block.end_marker_slot is None:
        end_text = "die Laufwerkstabelle hat keine Endmarke, das Ende ist unbekannt"
    elif end is None:
        end_text = "das Tabellenende ist unbrauchbar"
    else:
        end_text = f"Tabellenende bei Block {end}"
    step = StepDraft(
        STEP_TITLES[5],
        f"{plural(count, 'Laufwerk', 'Laufwerke')} übernommen; {end_text}.",
        cmd_offset(DRIVE_MAP_OFFSET, 0xE0),
    )
    for slot in dev_block.slots:
        severity, text = _slot_sentence(slot)
        step.add(
            severity,
            text,
            join_values(cmd_offset(DRIVE_MAP_OFFSET + slot.slot),
                         f"Byte ${slot.raw_byte:02X}", f"Block {slot.start_block}"),
            LogTarget(TARGET_SLOT, slot.slot),
        )
    if (
        drive_map is not None
        and dev_block.end_marker_slot is not None
        and drive_map.end_block is None
    ):
        step.add(HINT, (
            "Das Tabellenende liegt nicht hinter dem Start aller Datenträger und wird deshalb "
            "nicht verwendet."
        ), target=LogTarget(TARGET_SLOT, dev_block.end_marker_slot))
    return step
