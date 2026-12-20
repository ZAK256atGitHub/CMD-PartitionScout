"""Qt-free decoding of the CMD HD configuration block (Spec 014).

The block lies at X*$200 + $0400-$05FF: the system header ($0400-$04FF,
four operating system entries of 64 bytes) and the hardware block
($0500-$05FF: drive map, device parameters, signature). Every offset here
is relative to the start of the CMD HD (X*$200); in ``raw`` the index is
``offset - $0400``. Nothing is ever written.

Spec 017: The analysis log (``analysis_log.py``) describes this evaluation
step by step. Any change here must be reflected there (see CLAUDE.md).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from collections.abc import Sequence

from cmd_partitionscout.disk_layout import format_size
from cmd_partitionscout.disk_set import BLOCK_SIZE, MAX_LUN, MAX_SCSI_ID, DiskLayout


CONFIG_BLOCK_OFFSET = 0x400
CONFIG_BLOCK_SIZE = 0x200
SLOT_COUNT = 0x38
DRIVE_MAP_OFFSET = 0x500
DRIVE_MAP_END_OFFSET = 0x5E0
END_MARKER = 0xFF
CMD_SECTOR_SIZE = 256
SIGNATURE_TEXT = b"CMD HD  "
SIGNATURE_CODE = bytes.fromhex("8D 03 88 8E 02 88 EA 60")

# Field states (data-model.md DevBlockField.state)
NORMAL = "normal"
UNKNOWN = "unknown"
RESERVED_OK = "reserved_ok"
RESERVED_NONZERO = "reserved_nonzero"
ERROR = "error"

# Slot states (data-model.md DriveSlot.status)
SLOT_OK = "ok"
SLOT_END_MARKER = "end_marker"
SLOT_BEHIND_END = "behind_end"
SLOT_NO_END_MARKER = "no_end_marker"
SLOT_INVALID = "invalid_id_lun"
SLOT_DUPLICATE = "duplicate"
SLOT_END_BEFORE_START = "end_before_start"

# Row severities (data-model.md DriveRow.severity)
SEVERITY_NORMAL = "normal"
SEVERITY_MUTED = "muted"
SEVERITY_ERROR = "error"

SYSTEM_HEADER_GROUP = "System-Header"
DRIVE_MAP_GROUP = "Laufwerkstabelle"
PARAMETER_GROUP = "Geräteparameter"
SIGNATURE_GROUP = "Signatur"


@dataclass(frozen=True)
class DevBlockField:
    group: str
    name: str
    offset: int
    length: int
    raw: bytes
    value_text: str
    state: str = NORMAL
    tooltip: str = ""
    byte_offsets: tuple[int, ...] = ()
    # Summary lines (signature result, drive map summary) own no bytes of
    # their own for the coverage check (contracts/dev-block.md).
    summary: bool = False

    def __post_init__(self) -> None:
        if not self.byte_offsets:  # a length of 0 gives no offsets
            object.__setattr__(
                self, "byte_offsets", tuple(range(self.offset, self.offset + self.length))
            )


@dataclass(frozen=True)
class OsEntry:
    index: int
    base: int
    empty: bool
    title: str
    fields: tuple[DevBlockField, ...]


@dataclass(frozen=True)
class DriveSlot:
    slot: int
    raw_byte: int
    scsi_id: int
    lun: int
    start_block: int
    end_block: int | None
    status: str
    duplicate_of: int | None = None

    @property
    def byte_offsets(self) -> tuple[int, ...]:
        return tuple(base + self.slot for base in (0x500, 0x538, 0x570, 0x5A8))

    @property
    def blocks(self) -> int | None:
        if self.end_block is None or self.end_block <= self.start_block:
            return None
        return self.end_block - self.start_block

    @property
    def is_device(self) -> bool:
        """Read as a device by the drive map evaluation (Spec 013)."""
        return self.status in (SLOT_OK, SLOT_END_BEFORE_START)


@dataclass(frozen=True)
class DevBlock:
    raw: bytes
    os_entries: tuple[OsEntry, ...]
    fields: tuple[DevBlockField, ...]
    slots: tuple[DriveSlot, ...]
    end_marker_slot: int | None
    table_end_block: int | None
    signature_ok: bool

    @property
    def device_count(self) -> int:
        return sum(1 for slot in self.slots if slot.is_device)

    @property
    def invalid_count(self) -> int:
        return sum(1 for slot in self.slots if slot.status == SLOT_INVALID)

    @property
    def duplicate_count(self) -> int:
        return sum(1 for slot in self.slots if slot.status == SLOT_DUPLICATE)

    @property
    def ignored_count(self) -> int:
        return sum(1 for slot in self.slots if slot.status == SLOT_BEHIND_END)

    def summary_fields(self) -> tuple[DevBlockField, ...]:
        """Fields of the group "Laufwerkstabelle" (data-model.md)."""
        devices = [slot for slot in self.slots if slot.is_device]
        problems = [
            slot for slot in self.slots
            if slot.status in (SLOT_INVALID, SLOT_DUPLICATE, SLOT_BEHIND_END)
        ]
        fields = [
            DevBlockField(
                DRIVE_MAP_GROUP, "Laufwerke", DRIVE_MAP_OFFSET, 0, b"",
                str(len(devices)),
                tooltip="Anzahl der Einträge vor der Endmarke, die als Datenträger gelesen werden.",
                byte_offsets=tuple(DRIVE_MAP_OFFSET + slot.slot for slot in devices),
                summary=True,
            ),
        ]
        if self.end_marker_slot is not None:
            end_slot = self.slots[self.end_marker_slot]
            end_blocks = end_slot.start_block
            fields.append(DevBlockField(
                DRIVE_MAP_GROUP, "Endmarke", DRIVE_MAP_OFFSET + end_slot.slot, 0, b"",
                f"Slot {end_slot.slot}",
                byte_offsets=end_slot.byte_offsets,
                summary=True,
            ))
            fields.append(DevBlockField(
                DRIVE_MAP_GROUP, "Tabellenende", 0x538 + end_slot.slot, 0, b"",
                f"{end_blocks} Blöcke ({format_size(end_blocks * BLOCK_SIZE)})",
                tooltip="Startadresse der Endmarke = Ende des letzten Datenträgers.",
                byte_offsets=end_slot.byte_offsets[1:],
                summary=True,
            ))
        else:
            fields.append(DevBlockField(
                DRIVE_MAP_GROUP, "Endmarke", DRIVE_MAP_OFFSET, 0, b"", "keine", ERROR,
                tooltip="Die Laufwerkstabelle enthält keine Endmarke ($FF).",
                summary=True,
            ))
            fields.append(DevBlockField(
                DRIVE_MAP_GROUP, "Tabellenende", DRIVE_MAP_OFFSET, 0, b"", "unbekannt",
                summary=True,
            ))
        fields.append(DevBlockField(
            DRIVE_MAP_GROUP, "ungültig / doppelt / ignoriert", DRIVE_MAP_OFFSET, 0, b"",
            f"{self.invalid_count} / {self.duplicate_count} / {self.ignored_count}",
            ERROR if self.invalid_count or self.duplicate_count else NORMAL,
            tooltip="Ungültige ID/LUN, doppelte ID/LUN und Einträge hinter der Endmarke.",
            byte_offsets=tuple(DRIVE_MAP_OFFSET + slot.slot for slot in problems),
            summary=True,
        ))
        return tuple(fields)


@dataclass(frozen=True)
class DriveRow:
    slot: DriveSlot | None
    disk_index: int | None
    scsi_id: int | None
    lun: int | None
    start_block: int | None
    file_name: str
    file_size_bytes: int | None
    status_text: str
    severity: str
    tooltip: str = ""


# --- reading ---------------------------------------------------------------

def read_config_block(path: str | Path, cmd_hd_start_bytes: int) -> bytes | None:
    """512 bytes at X*$200 + $400, or ``None`` when they cannot be read."""
    try:
        file_path = Path(path)
        offset = cmd_hd_start_bytes + CONFIG_BLOCK_OFFSET
        if cmd_hd_start_bytes < 0:
            return None
        # A file ending inside the block yields fewer bytes here.
        with file_path.open("rb") as disk_file:
            disk_file.seek(offset)
            data = disk_file.read(CONFIG_BLOCK_SIZE)
    except (OSError, ValueError):
        return None
    if len(data) != CONFIG_BLOCK_SIZE:
        return None
    return data


# --- decoding --------------------------------------------------------------

def _big_endian(data: bytes) -> int:
    return int.from_bytes(data, "big")  # pragma: no mutate (equivalent: byteorder defaults to "big" from Python 3.11 on)


def _ascii(raw: bytes) -> str:
    return "".join(chr(value) if 0x20 <= value <= 0x7E else "." for value in raw)


def _sector_location(value: int) -> str:
    return f"Sektor ${value:04X} (Byte ${value * CMD_SECTOR_SIZE:04X})"


def _os_entry(raw: bytes, index: int) -> OsEntry:
    base = CONFIG_BLOCK_OFFSET + index * 0x40
    data = raw[base - CONFIG_BLOCK_OFFSET:base - CONFIG_BLOCK_OFFSET + 0x40]
    empty = not any(data)
    title = {0: "OS 0 – HD-DOS", 1: "OS 1 – GEOS-OS"}.get(index, f"OS {index}")
    group = f"{SYSTEM_HEADER_GROUP}/{title}"

    def part(relative: int, length: int) -> bytes:
        return data[relative:relative + length]

    pages = data[1]
    location = _big_endian(part(2, 2))
    checksum = _big_endian(part(4, 2))
    fields = (
        DevBlockField(group, "Zielseite", base, 1, part(0, 1), f"${data[0]:02X}",
                      tooltip="Speicherseite, in die das Betriebssystem geladen wird."),
        DevBlockField(group, "Seitenzahl", base + 1, 1, part(1, 1),
                      f"{pages} Seiten ({format_size(pages * CMD_SECTOR_SIZE)})",
                      tooltip="Größe in 256-Byte-Seiten."),
        DevBlockField(group, "Lage", base + 2, 2, part(2, 2), _sector_location(location),
                      tooltip="Lage ab X*$200 in 256-Byte-Sektoren (MSB zuerst)."),
        DevBlockField(group, "Prüfsumme", base + 4, 2, part(4, 2), f"${checksum:04X}"),
        DevBlockField(group, "unbekannt", base + 6, 10, part(6, 10), "unbekannt", UNKNOWN),
        DevBlockField(group, "Version", base + 0x10, 8, part(0x10, 8),
                      _ascii(part(0x10, 8)).lstrip()),
        DevBlockField(group, "Datum", base + 0x18, 8, part(0x18, 8), _ascii(part(0x18, 8))),
        DevBlockField(group, "unbekannt", base + 0x20, 32, data[0x20:], "unbekannt", UNKNOWN),
    )
    return OsEntry(index, base, empty, title, fields)


def _host_mask(value: int) -> str:
    ids = [f"ID {bit}" for bit in range(8) if value & (1 << bit)]  # pragma: no mutate (equivalent: the value is one byte, so bit 8 is never set)
    return ", ".join(ids) if ids else "keine"


def _device_mode(value: int) -> str:
    if value == 0x88:
        return "Swap 8"
    if value == 0x89:
        return "Swap 9"
    return str(value)


def _parameter_fields(raw: bytes) -> tuple[DevBlockField, ...]:
    def part(offset: int, length: int) -> bytes:
        return raw[offset - CONFIG_BLOCK_OFFSET:offset - CONFIG_BLOCK_OFFSET + length]

    def byte(offset: int) -> int:
        return raw[offset - CONFIG_BLOCK_OFFSET]

    reserved = part(0x5E8, 8)
    table_sector = _big_endian(part(0x5E6, 2))
    text = part(0x5F0, 8)
    code = raw[0x5F8 - CONFIG_BLOCK_OFFSET:]  # the last 8 bytes of the block
    signature_ok = text == SIGNATURE_TEXT and code == SIGNATURE_CODE
    group = PARAMETER_GROUP
    return (
        DevBlockField(group, "unbekannt", 0x5E0, 1, part(0x5E0, 1), "unbekannt", UNKNOWN),
        DevBlockField(group, "Geräteadresse", 0x5E1, 1, part(0x5E1, 1), str(byte(0x5E1)),
                      tooltip="Standard-Geräteadresse der CMD-HD."),
        DevBlockField(group, "Standardpartition", 0x5E2, 1, part(0x5E2, 1), str(byte(0x5E2))),
        DevBlockField(group, "Partitionsnummer (vermutlich)", 0x5E3, 1, part(0x5E3, 1),
                      str(byte(0x5E3)),
                      tooltip="Bedeutung laut Quellen unklar (DHD-Doku: Standardpartition)."),
        DevBlockField(group, "Geräteadresse / Swap (vermutlich)", 0x5E4, 1, part(0x5E4, 1),
                      _device_mode(byte(0x5E4)),
                      tooltip="Bei aktivem Swap 8/9 vermutlich $88/$89, sonst die Geräteadresse."),
        DevBlockField(group, "Host-ID-Maske", 0x5E5, 1, part(0x5E5, 1), _host_mask(byte(0x5E5)),
                      tooltip="2 hoch SCSI-ID des Hosts (üblicherweise ID 7 = $80)."),
        DevBlockField(group, "Lage Partitionstabelle", 0x5E6, 2, part(0x5E6, 2),
                      _sector_location(table_sector),
                      tooltip="Lage ab X*$200 in 256-Byte-Sektoren (MSB zuerst)."),
        DevBlockField(group, "reserviert", 0x5E8, 8, reserved,
                      "reserviert" if not any(reserved) else "reserviert (≠ $00)",
                      RESERVED_OK if not any(reserved) else RESERVED_NONZERO,
                      tooltip="Laut Quellen alle Bytes $00."),
        DevBlockField(SIGNATURE_GROUP, "Erkennungstext", 0x5F0, 8, text, f"„{_ascii(text)}“"),
        DevBlockField(SIGNATURE_GROUP, "Erkennungscode", 0x5F8, 8, code, code.hex(" ").upper(),
                      tooltip="Entspricht STA $8803, STX $8802, NOP, RTS."),
        DevBlockField(SIGNATURE_GROUP, "Signatur", 0x5F0, 16, text + code,
                      "gültig" if signature_ok else "ungültig",
                      NORMAL if signature_ok else ERROR,
                      summary=True),
    )


def _slots(raw: bytes) -> tuple[tuple[DriveSlot, ...], int | None]:
    table = raw[DRIVE_MAP_OFFSET - CONFIG_BLOCK_OFFSET:]

    def start_of(slot: int) -> int:
        return (table[slot + 0x38] << 16) | (table[slot + 0x70] << 8) | table[slot + 0xA8]

    slots: list[DriveSlot] = []
    end_slot: int | None = None
    seen: dict[tuple[int, int], int] = {}
    for slot in range(SLOT_COUNT):
        value = table[slot]
        scsi_id, lun = value >> 4, value & 0x0F
        start = start_of(slot)
        duplicate_of = None
        end = start_of(slot + 1) if end_slot is None and value != END_MARKER and slot < SLOT_COUNT - 1 else None
        if end_slot is not None:
            status = SLOT_BEHIND_END
            end = None
        elif value == END_MARKER:
            status = SLOT_END_MARKER
            end_slot = slot
        elif slot == SLOT_COUNT - 1:
            status = SLOT_NO_END_MARKER
        elif scsi_id > MAX_SCSI_ID or lun > MAX_LUN:
            status = SLOT_INVALID
        elif (scsi_id, lun) in seen:
            status = SLOT_DUPLICATE
            duplicate_of = seen[(scsi_id, lun)]
        else:
            seen[(scsi_id, lun)] = slot
            status = SLOT_END_BEFORE_START if end is not None and end <= start else SLOT_OK
        slots.append(DriveSlot(slot, value, scsi_id, lun, start, end, status, duplicate_of))
    return tuple(slots), end_slot


def parse_dev_block(raw: bytes) -> DevBlock:
    """Decode every byte of the configuration block (contracts/dev-block.md)."""
    if len(raw) != CONFIG_BLOCK_SIZE:
        raise ValueError(f"Konfigurationsblock muss {CONFIG_BLOCK_SIZE} Byte lang sein")
    raw = bytes(raw)
    os_entries = tuple(_os_entry(raw, index) for index in range(4))
    fields = _parameter_fields(raw)
    slots, end_slot = _slots(raw)
    signature = next(item for item in fields if item.summary)
    return DevBlock(
        raw=raw,
        os_entries=os_entries,
        fields=fields,
        slots=slots,
        end_marker_slot=end_slot,
        table_end_block=slots[end_slot].start_block if end_slot is not None else None,
        signature_ok=signature.state == NORMAL,
    )


# --- drive rows ------------------------------------------------------------

_SLOT_TEXTS = {
    SLOT_OK: ("ok", SEVERITY_NORMAL, ""),
    SLOT_END_MARKER: (
        "Endmarke", SEVERITY_NORMAL,
        "Endmarke der Laufwerkstabelle; ihre Startadresse ist das Tabellenende.",
    ),
    SLOT_BEHIND_END: (
        "hinter Endmarke (ignoriert)", SEVERITY_MUTED,
        "Der Eintrag steht hinter der Endmarke und wird ignoriert.",
    ),
    SLOT_NO_END_MARKER: (
        "keine Endmarke", SEVERITY_ERROR,
        "Die Laufwerkstabelle enthält keine Endmarke ($FF); das Ende des letzten "
        "Datenträgers ist daher unbekannt.",
    ),
    SLOT_INVALID: (
        "ungültige ID/LUN", SEVERITY_ERROR,
        "Erlaubt sind ID 0–6 und LUN 0–7; der Eintrag wird ignoriert.",
    ),
    SLOT_DUPLICATE: ("doppelt", SEVERITY_ERROR, ""),
    SLOT_END_BEFORE_START: (
        "Ende vor Start", SEVERITY_ERROR,
        "Der Start des folgenden Slots liegt nicht hinter dem Start dieses Eintrags.",
    ),
}


def _join(*parts: str) -> str:
    return "\n".join(part for part in parts if part)


def build_drive_rows(dev_block: DevBlock, layouts: Sequence[DiskLayout]) -> tuple[DriveRow, ...]:
    """56 slot rows plus one row per disk without drive map entry."""
    index_by_key = {
        (layout.scsi_id, layout.lun): index
        for index, layout in enumerate(layouts)
        if layout.in_drive_map
    }
    rows: list[DriveRow] = []
    for slot in dev_block.slots:
        text, severity, explanation = _SLOT_TEXTS[slot.status]
        if slot.status == SLOT_DUPLICATE:
            text = f"doppelt (Slot {slot.duplicate_of})"
            explanation = (
                f"ID {slot.scsi_id} / LUN {slot.lun} steht bereits in Slot {slot.duplicate_of}; "
                f"der Eintrag wird ignoriert."
            )
        disk_index = index_by_key.get((slot.scsi_id, slot.lun)) if slot.is_device else None
        file_name = ""
        file_size: int | None = None
        details: tuple[str, ...] = ()
        if disk_index is not None:
            layout = layouts[disk_index]
            file_name = layout.file_name
            details = tuple(note.detail for note in layout.notes)
            if layout.missing:
                if slot.status == SLOT_OK:
                    text, severity = "Datei fehlt", SEVERITY_ERROR
                    explanation = f"Die Datei {layout.file_name} fehlt."
            else:
                file_size = layout.file_size_bytes
        is_end = slot.status == SLOT_END_MARKER
        rows.append(DriveRow(
            slot=slot,
            disk_index=disk_index,
            scsi_id=None if is_end else slot.scsi_id,
            lun=None if is_end else slot.lun,
            start_block=slot.start_block,
            file_name=file_name,
            file_size_bytes=file_size,
            status_text=text,
            severity=severity,
            tooltip=_join(explanation, *details),
        ))

    for index, layout in enumerate(layouts):
        if layout.in_drive_map:
            continue
        notes = "\n".join(note.detail for note in layout.notes)
        rows.append(DriveRow(
            slot=None,
            disk_index=index,
            scsi_id=layout.scsi_id,
            lun=layout.lun,
            start_block=layout.start_block,
            file_name=layout.file_name,
            # A disk outside the drive map always has a file.
            file_size_bytes=layout.file_size_bytes,
            status_text="nicht in Laufwerkstabelle",
            severity=SEVERITY_NORMAL,
            tooltip=notes or (
                f"ID {layout.scsi_id} / LUN {layout.lun} steht nicht in der Laufwerkstabelle; "
                f"der Datenträger wurde hinter den übrigen angeordnet."
            ),
        ))
    return tuple(rows)
