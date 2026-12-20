"""Spec 014: decoding of the CMD HD configuration block."""

from pathlib import Path

import pytest

from cmd_partitionscout.dev_block import (
    CONFIG_BLOCK_OFFSET,
    CONFIG_BLOCK_SIZE,
    DRIVE_MAP_GROUP,
    ERROR,
    RESERVED_NONZERO,
    RESERVED_OK,
    SEVERITY_ERROR,
    SEVERITY_MUTED,
    SEVERITY_NORMAL,
    SLOT_BEHIND_END,
    SLOT_DUPLICATE,
    SLOT_END_BEFORE_START,
    SLOT_END_MARKER,
    SLOT_INVALID,
    SLOT_NO_END_MARKER,
    SLOT_OK,
    UNKNOWN,
    build_drive_rows,
    parse_dev_block,
    read_config_block,
)
from cmd_partitionscout.disk_set import build_disk_layouts, find_lun_files, read_drive_map
from lun_fixtures import build_dhd, write_lun


HEADER = {
    0x400: bytes.fromhex("94 6C 00 0E 26 05"),
    0x410: b"    1.9203/22/96",
    0x440: bytes.fromhex("03 02 00 7E C9 55"),
    0x450: b"    2.0003/22/96",
    0x5E0: bytes.fromhex("00 0A 01 01 0A 80 01 00"),
}


def dev_block_of(path: Path, start: int = 0):
    raw = read_config_block(path, start)
    assert raw is not None
    return parse_dev_block(raw)


def field(fields, name: str):
    return next(item for item in fields if item.name == name)


# --- read_config_block -------------------------------------------------------

def test_read_config_block_reads_512_bytes(tmp_path: Path) -> None:
    dhd = build_dhd(tmp_path / "a.dhd", 8, config=HEADER)
    raw = read_config_block(dhd, 0)
    assert raw is not None and len(raw) == CONFIG_BLOCK_SIZE
    assert raw[0] == 0x94


def test_read_config_block_rejects_short_files_and_bad_starts(tmp_path: Path) -> None:
    short = tmp_path / "short.dhd"
    short.write_bytes(bytes(0x5FF))
    assert read_config_block(short, 0) is None
    assert read_config_block(build_dhd(tmp_path / "a.dhd", 8), -1) is None
    assert read_config_block(build_dhd(tmp_path / "b.dhd", 3), 512) is None
    assert read_config_block(tmp_path / "missing.dhd", 0) is None


def test_parse_dev_block_rejects_wrong_length() -> None:
    for length in (100, CONFIG_BLOCK_SIZE - 1, CONFIG_BLOCK_SIZE + 1):
        with pytest.raises(ValueError) as error:
            parse_dev_block(bytes(length))
        assert str(error.value) == "Konfigurationsblock muss 512 Byte lang sein"


# --- fields -----------------------------------------------------------------

def test_os_entries_are_decoded(tmp_path: Path) -> None:
    block = dev_block_of(build_dhd(tmp_path / "a.dhd", 8, config=HEADER))
    assert [entry.title for entry in block.os_entries] == [
        "OS 0 – HD-DOS", "OS 1 – GEOS-OS", "OS 2", "OS 3",
    ]
    assert [entry.empty for entry in block.os_entries] == [False, False, True, True]
    dos = block.os_entries[0].fields
    assert field(dos, "Zielseite").value_text == "$94"
    assert field(dos, "Seitenzahl").value_text == "108 Seiten (27 KB)"
    assert field(dos, "Lage").value_text == "Sektor $000E (Byte $0E00)"
    assert field(dos, "Prüfsumme").value_text == "$2605"
    assert field(dos, "Version").value_text == "1.92"
    assert field(dos, "Datum").value_text == "03/22/96"
    assert field(dos, "unbekannt").state == UNKNOWN
    assert field(block.os_entries[1].fields, "Version").value_text == "2.00"


def test_device_parameters_are_decoded(tmp_path: Path) -> None:
    block = dev_block_of(build_dhd(tmp_path / "a.dhd", 8, config=HEADER))
    assert field(block.fields, "Geräteadresse").value_text == "10"
    assert field(block.fields, "Standardpartition").value_text == "1"
    assert field(block.fields, "Geräteadresse / Swap (vermutlich)").value_text == "10"
    assert field(block.fields, "Host-ID-Maske").value_text == "ID 7"
    # build_dhd puts the partition table at CMD sector 8, HEADER sets $0100
    assert field(block.fields, "Lage Partitionstabelle").value_text == "Sektor $0100 (Byte $10000)"
    assert field(block.fields, "reserviert").state == RESERVED_OK
    assert field(block.fields, "Signatur").value_text == "gültig"
    assert block.signature_ok


@pytest.mark.parametrize("value, text", [(0x88, "Swap 8"), (0x89, "Swap 9"), (0x0C, "12")])
def test_swap_mode(tmp_path: Path, value: int, text: str) -> None:
    block = dev_block_of(build_dhd(tmp_path / "a.dhd", 8, config={0x5E4: bytes([value])}))
    assert field(block.fields, "Geräteadresse / Swap (vermutlich)").value_text == text


def test_reserved_nonzero_and_invalid_signature_are_marked(tmp_path: Path) -> None:
    block = dev_block_of(build_dhd(
        tmp_path / "a.dhd", 8, config={0x5EA: b"\x01", 0x5FF: b"\x00"},
    ))
    assert field(block.fields, "reserviert").state == RESERVED_NONZERO
    signature = field(block.fields, "Signatur")
    assert signature.value_text == "ungültig" and signature.state == ERROR
    assert not block.signature_ok


def test_every_byte_belongs_to_exactly_one_field_or_slot(tmp_path: Path) -> None:
    """SC-003: fields plus slot bytes cover $0400-$05FF without overlap."""
    block = dev_block_of(build_dhd(tmp_path / "a.dhd", 8, config=HEADER))
    offsets: list[int] = []
    for entry in block.os_entries:
        for item in entry.fields:
            offsets.extend(item.byte_offsets)
    for item in block.fields:
        if not item.summary:
            offsets.extend(item.byte_offsets)
    for slot in block.slots:
        offsets.extend(slot.byte_offsets)
    assert sorted(offsets) == list(range(CONFIG_BLOCK_OFFSET, CONFIG_BLOCK_OFFSET + CONFIG_BLOCK_SIZE))


def test_summary_fields(tmp_path: Path) -> None:
    dhd = build_dhd(tmp_path / "a.dhd", 8, drive_map=[(0, 0, 0), (1, 0, 8)], table_end=20)
    summary = dev_block_of(dhd).summary_fields()
    assert all(item.group == DRIVE_MAP_GROUP for item in summary)
    assert field(summary, "Laufwerke").value_text == "2"
    assert field(summary, "Laufwerke").byte_offsets == (0x500, 0x501)
    assert field(summary, "Endmarke").value_text == "Slot 2"
    assert field(summary, "Endmarke").byte_offsets == (0x502, 0x53A, 0x572, 0x5AA)
    assert field(summary, "Tabellenende").value_text == "20 Blöcke (10 KB)"
    assert field(summary, "ungültig / doppelt / ignoriert").value_text == "0 / 0 / 53"


def test_summary_without_end_marker(tmp_path: Path) -> None:
    summary = dev_block_of(build_dhd(tmp_path / "a.dhd", 8, end_marker=False)).summary_fields()
    assert field(summary, "Endmarke").value_text == "keine"
    assert field(summary, "Endmarke").state == ERROR
    assert field(summary, "Tabellenende").value_text == "unbekannt"


# --- slots ------------------------------------------------------------------

def test_slot_status_rules(tmp_path: Path) -> None:
    dhd = build_dhd(tmp_path / "a.dhd", 8, raw_slots=[
        (0x00, 0),      # 0 ok
        (0x10, 10),     # 1 ok, end = start of slot 2 even though slot 2 is invalid
        (0x70, 30),     # 2 invalid ID
        (0x18, 40),     # 3 invalid LUN
        (0x10, 50),     # 4 duplicate of slot 1
        (0x20, 80),     # 5 end before start (slot 6 starts at 60)
        (0x30, 60),     # 6 ok
        (0xFF, 100),    # 7 end marker
        (0x40, 200),    # 8 behind end
        (0xFF, 300),    # 9 behind end
    ])
    block = dev_block_of(dhd)
    slots = block.slots
    assert len(slots) == 56
    assert [slot.status for slot in slots[:10]] == [
        SLOT_OK, SLOT_OK, SLOT_INVALID, SLOT_INVALID, SLOT_DUPLICATE,
        SLOT_END_BEFORE_START, SLOT_OK, SLOT_END_MARKER, SLOT_BEHIND_END, SLOT_BEHIND_END,
    ]
    assert all(slot.status == SLOT_BEHIND_END for slot in slots[8:])
    assert slots[1].end_block == 30 and slots[1].blocks == 20
    assert slots[4].duplicate_of == 1
    assert slots[5].end_block == 60 and slots[5].blocks is None
    assert slots[6].end_block == 100
    assert slots[7].end_block is None and slots[8].end_block is None
    assert block.end_marker_slot == 7 and block.table_end_block == 100
    assert slots[3].scsi_id == 1 and slots[3].lun == 8
    assert slots[1].byte_offsets == (0x501, 0x539, 0x571, 0x5A9)


def test_slot_55_without_end_marker(tmp_path: Path) -> None:
    block = dev_block_of(build_dhd(tmp_path / "a.dhd", 8, end_marker=False))
    assert block.slots[55].status == SLOT_NO_END_MARKER
    assert block.slots[55].end_block is None
    assert block.end_marker_slot is None and block.table_end_block is None


def test_slot_states_agree_with_read_drive_map(tmp_path: Path) -> None:
    dhd = build_dhd(tmp_path / "a.dhd", 8, raw_slots=[
        (0x00, 0), (0x70, 5), (0x10, 10), (0x00, 15), (0x21, 20), (0xFF, 40), (0x30, 50),
    ])
    block = dev_block_of(dhd)
    drive_map = read_drive_map(dhd, 0)
    assert [(slot.scsi_id, slot.lun, slot.start_block) for slot in block.slots if slot.is_device] == [
        (entry.scsi_id, entry.lun, entry.start_block) for entry in drive_map.entries
    ]


# --- drive rows -------------------------------------------------------------

def test_drive_rows_link_slots_to_disks(tmp_path: Path) -> None:
    dhd = build_dhd(tmp_path / "a.dhd", 8, drive_map=[(0, 0, 0), (0, 1, 8), (2, 0, 16)], table_end=24)
    write_lun(dhd, 0, 1, 8 * 512)
    write_lun(dhd, 3, 4, 4 * 512)  # not in the drive map
    layouts = build_disk_layouts(find_lun_files(dhd), read_drive_map(dhd, 0))
    rows = build_drive_rows(dev_block_of(dhd), layouts)
    assert len(rows) == 57

    first, second, third, end = rows[0], rows[1], rows[2], rows[3]
    assert (first.disk_index, first.file_name, first.file_size_bytes) == (0, "a.dhd", 8 * 512)
    assert first.status_text == "ok" and first.severity == SEVERITY_NORMAL
    assert (second.disk_index, second.file_name, second.status_text) == (1, "a.s01", "ok")
    assert third.status_text == "Datei fehlt" and third.severity == SEVERITY_ERROR
    assert third.file_size_bytes is None and third.file_name == "a.s20"
    assert "fehlt" in third.tooltip
    assert end.status_text == "Endmarke" and end.scsi_id is None and end.start_block == 24
    assert rows[4].status_text == "hinter Endmarke (ignoriert)" and rows[4].severity == SEVERITY_MUTED
    assert rows[4].disk_index is None

    extra = rows[56]
    assert extra.slot is None
    assert (extra.scsi_id, extra.lun, extra.file_name) == (3, 4, "a.s34")
    assert extra.status_text == "nicht in Laufwerkstabelle"
    assert extra.start_block == layouts[extra.disk_index].start_block == 24
    assert layouts[extra.disk_index].file_name == "a.s34"


def test_drive_rows_for_duplicates_and_invalid_slots(tmp_path: Path) -> None:
    dhd = build_dhd(tmp_path / "a.dhd", 8, raw_slots=[(0x00, 0), (0x00, 4), (0x7F, 6), (0xFF, 8)])
    layouts = build_disk_layouts(find_lun_files(dhd), read_drive_map(dhd, 0))
    rows = build_drive_rows(dev_block_of(dhd), layouts)
    assert rows[1].status_text == "doppelt (Slot 0)" and rows[1].severity == SEVERITY_ERROR
    assert "Slot 0" in rows[1].tooltip and rows[1].disk_index is None
    assert rows[2].status_text == "ungültige ID/LUN" and rows[2].disk_index is None
    assert len(rows) == 56


def test_end_marker_in_slot_0_makes_the_dhd_an_extra_row(tmp_path: Path) -> None:
    dhd = build_dhd(tmp_path / "a.dhd", 8, raw_slots=[(0xFF, 16)])
    layouts = build_disk_layouts(find_lun_files(dhd), read_drive_map(dhd, 0))
    rows = build_drive_rows(dev_block_of(dhd), layouts)
    assert rows[0].status_text == "Endmarke"
    assert rows[56].slot is None and rows[56].file_name == "a.dhd" and rows[56].disk_index == 0


def test_drive_row_texts_never_mention_a_device_limit(tmp_path: Path) -> None:
    dhd = build_dhd(tmp_path / "a.dhd", 8, end_marker=False)
    rows = build_drive_rows(dev_block_of(dhd), build_disk_layouts(find_lun_files(dhd), None))
    for row in rows:
        assert "55" not in row.status_text and "55" not in row.tooltip


# --- real data --------------------------------------------------------------

def test_real_viele_luns_config_block(real_image) -> None:
    # Spec 024: rebuild of the former drive56 set, written by HD-DOS in VICE.
    block = dev_block_of(real_image("viele_luns").path, 384 * 512)
    assert field(block.os_entries[0].fields, "Version").value_text == "1.92"
    assert field(block.os_entries[0].fields, "Datum").value_text == "03/22/96"
    assert field(block.os_entries[1].fields, "Version").value_text == "2.00"
    assert field(block.fields, "Geräteadresse").value_text == "8"
    assert field(block.fields, "Standardpartition").value_text == "1"
    assert block.signature_ok
    assert block.device_count == 55
    assert block.end_marker_slot == 55 and block.table_end_block == 3160064
    assert block.slots[54].raw_byte == 0x44  # last table entry: ID 4 / LUN 4


def test_real_viele_luns_dhd_alone_rows(real_dhd_alone) -> None:
    dhd = real_dhd_alone("viele_luns")
    layouts = build_disk_layouts(find_lun_files(dhd), read_drive_map(dhd, 384 * 512))
    rows = build_drive_rows(dev_block_of(dhd, 384 * 512), layouts)
    assert len(rows) == 56
    assert rows[0].status_text == "ok"
    assert all(row.status_text == "Datei fehlt" for row in rows[1:55])
    assert rows[55].status_text == "Endmarke" and rows[55].start_block == 3160064


def test_real_viele_luns_set_rows(real_image) -> None:
    """Spec 024 (replaces the skip for test_data/drive56/): 55 drives in table order, end marker, .s67."""
    import real_images

    image = real_image("viele_luns")
    start = 384 * 512
    layouts = build_disk_layouts(find_lun_files(image.path), read_drive_map(image.path, start))
    rows = build_drive_rows(dev_block_of(image.path, start), layouts)
    starts = real_images.expected_drive_starts("viele_luns")
    table = [tuple(d) for d in image.expected["c64"]["drives"]]
    assert len(table) == 55 and len(rows) == 57
    assert [(row.scsi_id, row.lun) for row in rows[:55]] == table
    assert [row.start_block for row in rows[:55]] == [starts[key] for key in table]
    assert all(row.status_text == "ok" for row in rows[:55])
    assert rows[55].status_text == "Endmarke" and rows[55].start_block == starts[None]
    assert rows[56].file_name == "viele_luns.s67" and rows[56].start_block == starts[None]


def test_real_leer_config_block(real_image) -> None:
    # Spec 021: configuration block written by HD-DOS in VICE.
    block = dev_block_of(real_image("leer").path, 384 * 512)
    assert block.end_marker_slot == 1 and block.table_end_block == 65536
    assert all(slot.status == SLOT_BEHIND_END for slot in block.slots[2:])
    assert field(block.fields, "Geräteadresse").value_text == "12"


# --- Spec 030: snapshots of every field, slot and row --------------------------

from cmd_partitionscout.dev_block import DevBlock  # noqa: E402
from cmd_partitionscout.disk_set import DiskLayout  # noqa: E402
from cmd_partitionscout.disk_set_analysis import analyse_disk_set  # noqa: E402
from snapshots import assert_matches_snapshot, jsonable  # noqa: E402


def _dev_block_data(dev_block: DevBlock, layouts: tuple[DiskLayout, ...]) -> dict:
    """Everything the views show of the configuration block (Spec 014)."""
    return {
        "os_entries": jsonable(dev_block.os_entries),
        "fields": jsonable(dev_block.fields),
        "summary_fields": jsonable(dev_block.summary_fields()),
        "slots": [
            dict(jsonable(slot), blocks=slot.blocks, is_device=slot.is_device, byte_offsets=list(slot.byte_offsets))
            for slot in dev_block.slots
        ],
        "end_marker_slot": dev_block.end_marker_slot,
        "table_end_block": dev_block.table_end_block,
        "signature_ok": dev_block.signature_ok,
        "counts": [dev_block.device_count, dev_block.invalid_count, dev_block.duplicate_count,
                   dev_block.ignored_count],
        "drive_rows": jsonable(build_drive_rows(dev_block, layouts)),
    }


@pytest.mark.parametrize("name", ["klein", "alle_typen", "altes_system", "luns_grenze"])
def test_dev_block_of_real_images_matches_snapshot(real_image, name: str) -> None:
    from cmd_partitionscout.disk_set import find_lun_files as lun_files_of

    path = real_image(name).path
    analysis = analyse_disk_set(path, lun_files_of(path))
    assert analysis.dev_block is not None
    assert_matches_snapshot(f"dev_block-{name}", _dev_block_data(analysis.dev_block, analysis.layouts))


def _synthetic_block(variant: str) -> bytes:
    """A configuration block with every special case of fields and slots."""
    raw = bytearray(CONFIG_BLOCK_SIZE)

    def put(offset: int, data: bytes) -> None:
        raw[offset - CONFIG_BLOCK_OFFSET:offset - CONFIG_BLOCK_OFFSET + len(data)] = data

    def slot(number: int, value: int, start: int) -> None:
        put(0x500 + number, bytes([value]))
        put(0x538 + number, bytes([(start >> 16) & 0xFF]))
        put(0x570 + number, bytes([(start >> 8) & 0xFF]))
        put(0x5A8 + number, bytes([start & 0xFF]))

    # OS 0 with values in every field, ASCII at its limits; OS 2 stays empty.
    put(0x400, bytes.fromhex("94 6C 12 34 AB CD") + bytes(range(1, 11)))
    put(0x410, b"  \x1f\x20\x7e\x7f1.9")
    put(0x418, b" 3/22/96")
    put(0x420, bytes(range(0x80, 0xA0)))
    put(0x440, bytes.fromhex("03 FF 00 7E C9 55"))
    put(0x4C0, bytes.fromhex("01"))
    if variant == "a":
        put(0x5E0, bytes.fromhex("07 1E 02 03 88 81 0F A0"))
        put(0x5E8, bytes.fromhex("00 00 00 00 00 00 00 01"))
        put(0x5F0, b"CMD HD  " + bytes.fromhex("8D 03 88 8E 02 88 EA 60"))
        for number in range(0x38):
            slot(number, 0xFF, 0xFFFFFF)
        slot(0, 0x00, 0)
        slot(1, 0x01, 0x10000)
        slot(2, 0x70, 5)          # ID 7: invalid
        slot(3, 0x08, 6)          # LUN 8: invalid
        slot(4, 0x01, 7)          # duplicate of slot 1
        slot(5, 0x02, 0x20000)    # end before start (next slot lies in front of it)
        slot(6, 0x03, 0x18000)
        slot(7, 0x05, 0x18001)    # file missing
        slot(8, 0xFF, 0x30000)    # end marker
        slot(9, 0x04, 0x30010)    # behind the end
    else:
        put(0x5E0, bytes.fromhex("00 09 00 00 89 00 00 01"))
        put(0x5F0, b"CMD HD  " + bytes.fromhex("8D 03 88 8E 02 88 EA 61"))
        for number in range(0x38):
            slot(number, 0x70, number)
        slot(0, 0x00, 0)
        slot(1, 0x06, 0x100)
    return bytes(raw)


@pytest.mark.parametrize("variant", ["a", "b"])
def test_dev_block_with_every_special_case_matches_snapshot(variant: str, tmp_path: Path) -> None:
    raw = _synthetic_block(variant)
    dhd = tmp_path / "s.dhd"
    dhd.write_bytes(bytes(CONFIG_BLOCK_OFFSET) + raw)
    with dhd.open("r+b") as dhd_file:  # sparse: only the configuration block holds data
        dhd_file.truncate(0x10000 * 512 + 512)
    for lun_number in (1, 2, 3, 6):
        write_lun(dhd, 0, lun_number, 1024)
    write_lun(dhd, 1, 1, 512)  # not in the drive map
    layouts = build_disk_layouts(find_lun_files(dhd), read_drive_map(dhd, 0))
    assert_matches_snapshot(f"dev_block-synthetisch-{variant}", _dev_block_data(parse_dev_block(raw), layouts))


def test_a_following_slot_at_the_same_start_is_end_before_start() -> None:
    raw = bytearray(CONFIG_BLOCK_SIZE)
    table = 0x500 - CONFIG_BLOCK_OFFSET
    for slot, value, start in [(0, 0x00, 0), (1, 0x01, 100), (2, 0x02, 100), (3, 0x03, 101), (4, 0xFF, 200)]:
        raw[table + slot] = value
        raw[table + 0x38 + slot], raw[table + 0x70 + slot], raw[table + 0xA8 + slot] = start.to_bytes(3, "big")
    for slot in range(5, 0x38):
        raw[table + slot] = 0xFF
    block = parse_dev_block(bytes(raw))
    assert [(s.status, s.end_block) for s in block.slots[:4]] == [
        (SLOT_OK, 100), (SLOT_END_BEFORE_START, 100), (SLOT_OK, 101), (SLOT_OK, 200)]


def test_a_disk_outside_the_drive_map_shows_all_its_notes_line_by_line(tmp_path: Path) -> None:
    dhd = build_dhd(tmp_path / "d.dhd", 64, drive_map=[(0, 0, 0)], table_end=64)
    write_lun(dhd, 0, 1, 1000)  # not in the drive map and no multiple of 512
    layouts = build_disk_layouts(find_lun_files(dhd), read_drive_map(dhd, 0))
    row = build_drive_rows(dev_block_of(dhd), layouts)[-1]
    assert (row.slot, row.status_text, row.file_size_bytes) == (None, "nicht in Laufwerkstabelle", 1000)
    assert row.tooltip == (
        "ID 0 / LUN 1 steht nicht in der Laufwerkstabelle der DHD-Datei; "
        "der Datenträger wurde lückenlos hinter den übrigen angeordnet.\n"
        "Die Dateigröße (1000 Byte) ist kein Vielfaches von 512 Byte; "
        "VICE bindet diese Datei nicht ein. Der angebrochene Block wird mitgezählt."
    )
