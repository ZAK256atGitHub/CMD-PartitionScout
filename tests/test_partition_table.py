from pathlib import Path

from cmd_partitionscout.partition_table import (
    cmd_sectors_to_bytes,
    scsi_blocks_to_bytes,
    decode_petascii,
    find_partition_table_location,
    read_partition_table,
)


def make_partition_entry(
    partition_type: int,
    name: str,
    start_blocks: int,
    size_blocks: int,
) -> bytes:
    raw = bytearray(32)
    raw[0:2] = b"\x00\x00"
    raw[2] = partition_type
    raw[3:5] = b"\x00\x00"

    name_bytes = bytearray(name.encode("latin-1", errors="replace")[:16])
    name_bytes.extend(b"\xa0" * (16 - len(name_bytes)))
    raw[5:21] = name_bytes

    raw[21:24] = start_blocks.to_bytes(3, "big")
    raw[24:30] = b"\x00" * 6
    raw[30:32] = size_blocks.to_bytes(2, "big")
    return bytes(raw)


def make_table_sector(entries: list[bytes], next_track: int = 0, next_sector: int = 0xFF) -> bytes:
    sector = bytearray(256)
    for index, entry in enumerate(entries[:8]):
        entry_offset = index * 32
        sector[entry_offset:entry_offset + 32] = entry
    sector[0] = next_track
    sector[1] = next_sector
    return bytes(sector)


TABLE_SECTOR_COUNT = 32
IMAGE_SIZE = 0x400000
CMD_HD_START = 0x400
X_BLOCKS = CMD_HD_START // 512
TABLE_SECTOR_OFFSET = 4


def system_entry() -> bytes:
    return make_partition_entry(0xFF, "SYSTEM", X_BLOCKS, 0x90)


def build_chained_image(
    tmp_path: Path,
    name: str,
    entries_by_sector: dict[int, list[bytes]],
    links: dict[int, tuple[int, int]] | None = None,
) -> Path:
    """Build a DHD image whose table is one track of 32 sectors.

    Sector i links to track 1 / sector i+1 and the last sector ends with 00 FF,
    as in real CMD HD images. ``links`` overrides the link of single sectors.
    """
    data = bytearray(IMAGE_SIZE)
    table_offset = CMD_HD_START + TABLE_SECTOR_OFFSET * 256
    for sector_index in range(TABLE_SECTOR_COUNT):
        if sector_index < TABLE_SECTOR_COUNT - 1:
            next_track, next_sector = 1, sector_index + 1
        else:
            next_track, next_sector = 0, 0xFF
        if links and sector_index in links:
            next_track, next_sector = links[sector_index]
        offset = table_offset + sector_index * 256
        data[offset:offset + 256] = make_table_sector(
            entries_by_sector.get(sector_index, []),
            next_track=next_track,
            next_sector=next_sector,
        )
    configuration = CMD_HD_START + 0x500
    data[configuration + 0xE6:configuration + 0xE8] = TABLE_SECTOR_OFFSET.to_bytes(2, "big")
    file_path = tmp_path / name
    file_path.write_bytes(data)
    return file_path


def test_unit_helpers_keep_scsi_blocks_and_cmd_sectors_separate() -> None:
    assert scsi_blocks_to_bytes(1) == 512
    assert cmd_sectors_to_bytes(1) == 256


def test_find_table_location_uses_e6_e7_cmd_sectors(tmp_path: Path) -> None:
    file_path = tmp_path / "table-location.dhd"
    data = bytearray(0x3000)
    cmd_hd_start = 0x400
    configuration = cmd_hd_start + 0x500
    data[configuration + 0xE6:configuration + 0xE8] = (4).to_bytes(2, "big")
    file_path.write_bytes(data)

    location = find_partition_table_location(file_path, cmd_hd_start)

    assert location is not None
    assert location.table_sector_offset == 4
    assert location.table_byte_offset == cmd_hd_start + 4 * 256


def test_petascii_decoding_removes_a0_padding() -> None:
    raw_name = b"TEST" + b"\xa0" * 12

    assert decode_petascii(raw_name) == "TEST"


def test_petascii_shifted_letters_are_shown_as_lower_case() -> None:
    raw_name = bytes([0x41, 0xC1, 0x5A, 0xDA, 0x31]) + b"\xa0" * 11

    assert decode_petascii(raw_name) == "AaZz1"


def test_valid_table_reads_system_and_native_partitions(tmp_path: Path) -> None:
    file_path = tmp_path / "valid-table.dhd"
    data = bytearray(0x400000)
    cmd_hd_start = 0x400

    system_entry = make_partition_entry(0xFF, "SYSTEM", cmd_hd_start // 512, 0x90)
    native_entry = make_partition_entry(0x01, "DATA", 0x290, 0x200)
    empty_entry = make_partition_entry(0x00, "", 0, 0)

    table_offset = cmd_hd_start + 4 * 256
    data[table_offset:table_offset + 256] = make_table_sector([system_entry, native_entry, empty_entry])

    data[cmd_hd_start + 0x500 + 0xE6:cmd_hd_start + 0x500 + 0xE8] = (4).to_bytes(2, "big")

    file_path.write_bytes(data)

    result = read_partition_table(file_path, cmd_hd_start)

    assert result.status == "success"
    assert len(result.partitions) == 2
    assert result.partitions[0].is_system_partition is True
    assert result.partitions[0].partition_name == "SYSTEM"
    assert result.partitions[1].partition_name == "DATA"
    assert result.partitions[0].raw_data == b"\x00\xff" + system_entry[2:]


def test_empty_entries_do_not_receive_partition_ids(tmp_path: Path) -> None:
    file_path = tmp_path / "empty-table.dhd"
    data = bytearray(0x5000)
    cmd_hd_start = 0x400
    table_offset = cmd_hd_start + 2 * 256
    data[table_offset:table_offset + 256] = make_table_sector([make_partition_entry(0x00, "", 0, 0)])
    data[cmd_hd_start + 0x500 + 0xE6:cmd_hd_start + 0x500 + 0xE8] = (2).to_bytes(2, "big")
    file_path.write_bytes(data)

    result = read_partition_table(file_path, cmd_hd_start)

    assert result.status == "success"
    assert result.partitions == ()


def test_chained_table_reads_all_sectors_in_order(tmp_path: Path) -> None:
    file_path = build_chained_image(tmp_path, "chained-table.dhd", {
        0: [system_entry(), make_partition_entry(0x01, "FIRST", 0x100, 0x10)],
        1: [make_partition_entry(0x02, "SECOND", 0x200, 0x10)],
        31: [b"\x00" * 32] * 7 + [make_partition_entry(0x04, "LAST", 0x300, 0x10)],
    })

    result = read_partition_table(file_path, CMD_HD_START)

    assert result.status == "success"
    assert len(result.sectors) == TABLE_SECTOR_COUNT
    assert [partition.partition_name for partition in result.partitions] == [
        "SYSTEM",
        "FIRST",
        "SECOND",
        "LAST",
    ]
    assert [partition.partition_number for partition in result.partitions] == [0, 1, 8, 255]
    assert [partition.order for partition in result.partitions] == [0, 1, 2, 3]


def test_cyclic_table_is_rejected_without_loop(tmp_path: Path) -> None:
    file_path = build_chained_image(
        tmp_path,
        "cycle-table.dhd",
        {0: [system_entry()]},
        links={3: (1, 1)},
    )

    result = read_partition_table(file_path, CMD_HD_START)

    assert result.status == "invalid_chain"
    assert result.partitions == ()


def test_invalid_links_are_rejected(tmp_path: Path) -> None:
    for name, link in (
        ("zero-zero.dhd", (0, 0)),
        ("wrong-track.dhd", (2, 1)),
        ("sector-out-of-track.dhd", (1, 32)),
    ):
        file_path = build_chained_image(tmp_path, name, {0: [system_entry()]}, links={0: link})

        result = read_partition_table(file_path, CMD_HD_START)

        assert result.status == "invalid_chain", name
        assert result.partitions == (), name


def test_partition_number_follows_slot_after_deleted_entry(tmp_path: Path) -> None:
    empty = b"\x00" * 32
    file_path = build_chained_image(tmp_path, "deleted-entry.dhd", {
        0: [system_entry(), empty, empty, make_partition_entry(0x01, "SLOT3", 0x100, 0x10)],
    })

    result = read_partition_table(file_path, CMD_HD_START)

    assert result.status == "success"
    assert [partition.partition_number for partition in result.partitions] == [0, 3]
    assert [partition.order for partition in result.partitions] == [0, 1]


def test_only_slot_zero_can_be_system_partition(tmp_path: Path) -> None:
    file_path = build_chained_image(tmp_path, "system-slot.dhd", {
        0: [
            system_entry(),
            make_partition_entry(0x01, "DATA", 0x100, 0x10),
            make_partition_entry(0xFF, "FAKE-SYSTEM", 0x200, 0x90),
        ],
    })

    result = read_partition_table(file_path, CMD_HD_START)

    assert result.status == "success"
    assert [partition.partition_name for partition in result.partitions] == ["SYSTEM", "DATA"]
    assert [partition.is_system_partition for partition in result.partitions] == [True, False]


def test_system_partition_must_start_at_cmd_hd_start(tmp_path: Path) -> None:
    file_path = build_chained_image(tmp_path, "system-start.dhd", {
        0: [
            make_partition_entry(0xFF, "SYSTEM", X_BLOCKS + 1, 0x90),
            make_partition_entry(0x01, "DATA", 0x100, 0x10),
        ],
    })

    result = read_partition_table(file_path, CMD_HD_START)

    assert result.status == "success"
    assert [partition.partition_name for partition in result.partitions] == ["DATA"]
    assert all(not partition.is_system_partition for partition in result.partitions)


def test_partition_ending_beyond_file_is_kept_and_logged(tmp_path: Path, caplog) -> None:
    # Truncated images (e.g. from emulators) lack unwritten blocks at the end;
    # the table entry still describes a real partition (Spec 009 FR-004/FR-005).
    file_blocks = IMAGE_SIZE // 512
    file_path = build_chained_image(tmp_path, "beyond-end.dhd", {
        0: [
            system_entry(),
            make_partition_entry(0x01, "FITS", file_blocks - 0x10, 0x10),
            make_partition_entry(0x01, "TOO-BIG", file_blocks - 0x10, 0x11),
        ],
    })

    with caplog.at_level("WARNING", logger="cmd_partitionscout.partition_table"):
        result = read_partition_table(file_path, CMD_HD_START)

    assert result.status == "success"
    assert [partition.partition_name for partition in result.partitions] == ["SYSTEM", "FITS", "TOO-BIG"]
    assert [partition.extends_beyond_file_end for partition in result.partitions] == [False, False, True]
    assert result.partitions[2].size_scsi_blocks == 0x11
    assert "Partition 2" in caplog.text
    assert "Dateiende" in caplog.text


X64SC_X_BLOCKS = 384
X64SC_FILE_BLOCKS = 66590
X64SC_TABLE_SECTOR_OFFSET = 0x100  # table at 0x40000, as in the real image
X64SC_REFERENCE = [
    # (number, type, name, type name, start, size, beyond file end)
    (0, 0xFF, "SYSTEM", "Systempartition", 384, 144, False),
    (1, 0x01, "65280", "Native", 528, 32640, False),
    (2, 0x01, "2", "Native", 33168, 32640, False),
    (3, 0x04, "1581", "1581", 65808, 1600, True),
]


def build_truncated_x64sc_like_image(tmp_path: Path) -> Path:
    """Rebuild the partition layout of the former local file empty_x64sc_.dhd.

    The file ends 818 blocks before the end of partition 3, like the real
    (unversioned) emulator image. Written sparse to keep the test fast.
    """
    cmd_hd_start = X64SC_X_BLOCKS * 512
    table_offset = cmd_hd_start + X64SC_TABLE_SECTOR_OFFSET * 256
    file_path = tmp_path / "x64sc-like.dhd"
    with file_path.open("wb") as image:
        image.truncate(X64SC_FILE_BLOCKS * 512)
        image.seek(cmd_hd_start + 0x500 + 0xE6)
        image.write(X64SC_TABLE_SECTOR_OFFSET.to_bytes(2, "big"))
        entries = [
            make_partition_entry(partition_type, name, start, size)
            for _, partition_type, name, _, start, size, _ in X64SC_REFERENCE
        ]
        for sector_index in range(TABLE_SECTOR_COUNT):
            last = sector_index == TABLE_SECTOR_COUNT - 1
            image.seek(table_offset + sector_index * 256)
            image.write(make_table_sector(
                entries if sector_index == 0 else [],
                next_track=0 if last else 1,
                next_sector=0xFF if last else sector_index + 1,
            ))
    return file_path


def assert_matches_x64sc_reference(result) -> None:
    assert result.status == "success"
    actual = [
        (
            partition.partition_number,
            partition.partition_type,
            partition.partition_name,
            partition.partition_type_name,
            partition.start_scsi_blocks,
            partition.size_scsi_blocks,
            partition.extends_beyond_file_end,
        )
        for partition in result.partitions
    ]
    assert actual == X64SC_REFERENCE


def test_truncated_image_like_empty_x64sc_keeps_all_partitions(tmp_path: Path, caplog) -> None:
    file_path = build_truncated_x64sc_like_image(tmp_path)

    with caplog.at_level("WARNING", logger="cmd_partitionscout.partition_table"):
        result = read_partition_table(file_path, X64SC_X_BLOCKS * 512)

    assert_matches_x64sc_reference(result)
    assert "Partition 3" in caplog.text
    assert "Dateiende" in caplog.text


def test_unknown_partition_type_is_preserved_as_unbekannt(tmp_path: Path) -> None:
    file_path = tmp_path / "unknown-type.dhd"
    data = bytearray(0x400000)
    cmd_hd_start = 0x400
    table_offset = cmd_hd_start + 2 * 256
    data[table_offset:table_offset + 256] = make_table_sector([
        make_partition_entry(0xFE, "FREMDE", 0x300, 0x100)
    ])
    data[cmd_hd_start + 0x500 + 0xE6:cmd_hd_start + 0x500 + 0xE8] = (2).to_bytes(2, "big")
    file_path.write_bytes(data)

    result = read_partition_table(file_path, cmd_hd_start)

    assert result.status == "success"
    assert len(result.partitions) == 1
    assert result.partitions[0].partition_type_name == "Unbekannt"




def read_real_partition_table(file_path: Path):
    from cmd_partitionscout.dhd_analysis import find_cmd_hd_signature

    signature = find_cmd_hd_signature(file_path)
    assert signature.x_blocks is not None
    return read_partition_table(file_path, signature.x_blocks * 512)


def test_real_viele_luns_matches_c64_partition_list(real_image) -> None:
    # Spec 024: rebuild of the former drive56 set; reference is the $=P list.
    from tools.vice_testdata.expected import app_type

    image = real_image("viele_luns")
    result = read_real_partition_table(image.path)

    assert result.status == "success"
    expected = sorted(image.expected["c64"]["partitions"], key=lambda p: p["number"])
    assert [(p.partition_number, p.partition_name, p.partition_type_name) for p in result.partitions] == [
        (p["number"], p["name"], app_type(p["type_text"])) for p in expected
    ]
    assert len(result.sectors) == 32


def test_real_alle_typen_matches_c64_partition_list(real_image) -> None:
    # Spec 021: reference is the $=P list read from the emulated C64.
    from tools.vice_testdata.expected import app_type

    image = real_image("alle_typen")
    result = read_real_partition_table(image.path)
    c64 = sorted(image.expected["c64"]["partitions"], key=lambda p: p["number"])
    assert [(p.partition_number, p.partition_name, p.partition_type_name) for p in result.partitions] == [
        (p["number"], p["name"], app_type(p["type_text"])) for p in c64
    ]
    assert not any(p.extends_beyond_file_end for p in result.partitions)


def test_out_of_file_table_location_is_rejected(tmp_path: Path) -> None:
    file_path = tmp_path / "out-of-file.dhd"
    data = bytearray(0x1000)
    cmd_hd_start = 0x400
    data[cmd_hd_start + 0x500 + 0xE6:cmd_hd_start + 0x500 + 0xE8] = (0xFFFF).to_bytes(2, "big")
    file_path.write_bytes(data)

    result = read_partition_table(file_path, cmd_hd_start)

    assert result.status == "invalid_location"
    assert result.partitions == ()


def test_overlapping_partitions_log_warning_without_changing_result(tmp_path: Path, caplog) -> None:
    file_path = build_chained_image(tmp_path, "overlap.dhd", {
        0: [
            system_entry(),
            make_partition_entry(0x01, "A", 0x100, 0x20),
            make_partition_entry(0x01, "B", 0x110, 0x20),
        ],
    })

    with caplog.at_level("WARNING", logger="cmd_partitionscout.partition_table"):
        result = read_partition_table(file_path, CMD_HD_START)

    assert result.status == "success"
    assert [partition.partition_name for partition in result.partitions] == ["SYSTEM", "A", "B"]
    assert "Überlappende Partitionen" in caplog.text
    # Named by slot number (A = 1, B = 2), not by internal ID (2, 3).
    assert "Partition 1 und Partition 2" in caplog.text


# --- Spec 017: shared decision rules and stop position ---------------------

from cmd_partitionscout.partition_model import PartitionEntry, PartitionTableLocation
from cmd_partitionscout.partition_table import (
    ENTRY_ACCEPTED,
    ENTRY_EMPTY,
    ENTRY_REJECTED_SYSTEM,
    entry_decision,
    overlapping_pairs,
)

LOCATION = PartitionTableLocation(CMD_HD_START, TABLE_SECTOR_OFFSET, CMD_HD_START + TABLE_SECTOR_OFFSET * 256)


def test_entry_decision_kinds() -> None:
    assert entry_decision(make_partition_entry(0x00, "", 0, 0), 3, LOCATION).kind == ENTRY_EMPTY
    assert entry_decision(system_entry(), 0, LOCATION).kind == ENTRY_ACCEPTED
    assert entry_decision(make_partition_entry(0x01, "GAMES", 400, 100), 4, LOCATION).kind == ENTRY_ACCEPTED

    wrong_number = entry_decision(system_entry(), 2, LOCATION)
    assert wrong_number.kind == ENTRY_REJECTED_SYSTEM and wrong_number.reason
    wrong_start = entry_decision(make_partition_entry(0xFF, "SYSTEM", 0, 0x90), 0, LOCATION)
    assert wrong_start.kind == ENTRY_REJECTED_SYSTEM and wrong_start.reason
    assert entry_decision(make_partition_entry(0x01, "A", 1, 1), 1, LOCATION).reason == ""


def _entry(number: int, start: int, size: int) -> PartitionEntry:
    return PartitionEntry(number, number, number, False, 1, "Native", f"P{number}", start, size, bytes(32))


def test_overlapping_pairs() -> None:
    assert overlapping_pairs([_entry(1, 0, 10), _entry(2, 10, 10)]) == ()
    first, second = _entry(1, 0, 10), _entry(2, 5, 10)
    assert overlapping_pairs([second, first]) == ((first, second),)
    same_a, same_b = _entry(1, 20, 4), _entry(2, 20, 4)
    assert len(overlapping_pairs([same_a, same_b])) == 1


def test_invalid_chain_keeps_read_sectors_and_stop_offset(tmp_path: Path) -> None:
    file_path = build_chained_image(tmp_path, "bad-link.dhd", {0: [system_entry()]}, links={2: (2, 1)})

    result = read_partition_table(file_path, CMD_HD_START)

    assert result.status == "invalid_chain"
    assert result.location == LOCATION
    assert len(result.sectors) == 3
    assert result.stop_offset == LOCATION.table_byte_offset + 2 * 256


def test_cycle_stop_offset_names_repeated_sector(tmp_path: Path) -> None:
    file_path = build_chained_image(tmp_path, "cycle.dhd", {0: [system_entry()]}, links={3: (1, 1)})

    result = read_partition_table(file_path, CMD_HD_START)

    assert result.status == "invalid_chain"
    assert len(result.sectors) == 4
    assert result.stop_offset == LOCATION.table_byte_offset + 256


def test_unexpected_end_of_file_keeps_stop_offset(tmp_path: Path) -> None:
    file_path = build_chained_image(tmp_path, "short.dhd", {0: [system_entry()]})
    data = file_path.read_bytes()
    # Behind the configuration block ($5E6-$5E7) but inside table sector 1.
    cut = LOCATION.table_byte_offset + 256 + 0xF0
    file_path.write_bytes(data[:cut])

    result = read_partition_table(file_path, CMD_HD_START)

    assert result.status == "unexpected_end_of_file"
    assert len(result.sectors) == 1
    assert result.stop_offset == LOCATION.table_byte_offset + 256


def test_success_result_has_no_stop_offset(tmp_path: Path) -> None:
    file_path = build_chained_image(tmp_path, "ok.dhd", {0: [system_entry()]})

    result = read_partition_table(file_path, CMD_HD_START)

    assert result.status == "success"
    assert result.stop_offset is None


# --- Spec 029: remnants of deleted partitions ------------------------------

from cmd_partitionscout.partition_table import ENTRY_DELETED  # noqa: E402


def _deleted_entry(name: str, start: int, size: int) -> bytes:
    """Entry as after deleting with HD-Tools: only the type byte is 00."""
    return make_partition_entry(0x00, name, start, size)


def test_entry_decision_tells_empty_entries_from_remnants() -> None:
    """T002: empty, remnant (name, start only, size only), reserved bytes do not count."""
    assert entry_decision(b"\x00" * 32, 3, LOCATION).kind == ENTRY_EMPTY
    assert entry_decision(_deleted_entry("", 0, 0), 3, LOCATION).kind == ENTRY_EMPTY  # Name only $A0
    assert entry_decision(_deleted_entry("DRITTE", 870, 1600), 3, LOCATION).kind == ENTRY_DELETED
    assert entry_decision(_deleted_entry("NAME", 0, 0), 3, LOCATION).kind == ENTRY_DELETED
    assert entry_decision(_deleted_entry("", 870, 0), 3, LOCATION).kind == ENTRY_DELETED
    assert entry_decision(_deleted_entry("", 0, 1600), 3, LOCATION).kind == ENTRY_DELETED

    reserved = bytearray(32)
    reserved[3:5] = b"\x12\x34"
    reserved[24:30] = b"\x01\x02\x03\x04\x05\x06"
    assert entry_decision(bytes(reserved), 3, LOCATION).kind == ENTRY_EMPTY


def test_entry_decision_slot_zero_ignores_the_chain_bytes() -> None:
    """T002, spec edge case „Rest auf Platz 0“: bytes 0–1 are the sector chain."""
    chained = bytearray(32)
    chained[0:2] = b"\x01\x01"
    assert entry_decision(bytes(chained), 0, LOCATION).kind == ENTRY_EMPTY
    remnant = bytearray(_deleted_entry("SYSTEM", X_BLOCKS, 0x90))
    remnant[0:2] = b"\x01\x01"
    assert entry_decision(bytes(remnant), 0, LOCATION).kind == ENTRY_DELETED


def test_read_partition_table_collects_remnants_separately(tmp_path: Path) -> None:
    """T003: remnants in ``deleted`` by number, partitions and IDs unchanged."""
    empty = b"\x00" * 32
    with_remnants = build_chained_image(tmp_path, "remnants.dhd", {
        0: [system_entry(), make_partition_entry(0x01, "ERSTE", 0x100, 0x10),
            _deleted_entry("DRITTE", 0x110, 0x40), empty, make_partition_entry(0x02, "VIERTE", 0x110, 0x20)],
        1: [empty, empty, _deleted_entry("", 0x200, 0)],
    })
    without_remnants = build_chained_image(tmp_path, "plain.dhd", {
        0: [system_entry(), make_partition_entry(0x01, "ERSTE", 0x100, 0x10),
            empty, empty, make_partition_entry(0x02, "VIERTE", 0x110, 0x20)],
    })

    result = read_partition_table(with_remnants, CMD_HD_START)
    plain = read_partition_table(without_remnants, CMD_HD_START)

    assert result.status == "success"
    assert result.partitions == plain.partitions
    assert [p.partition_id for p in result.partitions] == [1, 2, 3]
    # In this test image table sector 1 lies above the configuration block;
    # its bytes $E6/$E7 (location of the table) appear as remnant 15 in both images.
    assert [d.partition_number for d in plain.deleted] == [15]
    assert [d.partition_number for d in result.deleted] == [2, 10, 15]
    first, second, _config = result.deleted
    assert (first.partition_name, first.start_scsi_blocks, first.size_scsi_blocks) == ("DRITTE", 0x110, 0x40)
    assert first.byte_offset == LOCATION.table_byte_offset + 2 * 32
    assert first.raw_data == _deleted_entry("DRITTE", 0x110, 0x40)
    assert (second.partition_name, second.start_scsi_blocks, second.size_scsi_blocks) == ("", 0x200, 0)
    assert second.byte_offset == LOCATION.table_byte_offset + 256 + 2 * 32
    assert overlapping_pairs(result.partitions) == ()


def test_remnants_are_dropped_when_the_table_is_invalid(tmp_path: Path) -> None:
    """T003: no remnants after an abort (like no partitions)."""
    file_path = build_chained_image(tmp_path, "bad-remnant.dhd", {
        0: [system_entry(), _deleted_entry("WEG", 0x100, 0x10)],
    }, links={2: (2, 1)})

    result = read_partition_table(file_path, CMD_HD_START)

    assert result.status == "invalid_chain"
    assert result.deleted == ()


# --- files that are too short or cannot be read --------------------------------

def test_file_ending_inside_the_configuration_block_has_no_table_location(tmp_path: Path) -> None:
    cmd_hd_start = 0x400
    file_path = tmp_path / "short.dhd"
    # Ends one byte before the table pointer at $E6/$E7 is complete.
    file_path.write_bytes(bytes(cmd_hd_start + 0x500 + 0xE7))

    assert find_partition_table_location(file_path, cmd_hd_start) is None
    assert read_partition_table(file_path, cmd_hd_start).status == "invalid_location"


def test_unreadable_file_has_no_table_location(tmp_path: Path, monkeypatch) -> None:
    file_path = tmp_path / "unreadable.dhd"
    file_path.write_bytes(bytes(0x1000))

    def failing_open(self, *args, **kwargs):
        raise PermissionError("denied")

    monkeypatch.setattr(Path, "open", failing_open)

    assert find_partition_table_location(file_path, 0) is None
    assert read_partition_table(file_path, 0).status == "invalid_location"


def test_read_error_while_reading_the_table_is_an_invalid_table(tmp_path: Path, monkeypatch) -> None:
    import cmd_partitionscout.partition_table as partition_table_module

    directory = tmp_path / "folder.dhd"
    directory.mkdir()
    location = PartitionTableLocation(cmd_hd_start_bytes=0, table_sector_offset=0, table_byte_offset=0)
    # The location was found, then the file cannot be opened any more.
    monkeypatch.setattr(partition_table_module, "find_partition_table_location", lambda *_: location)

    result = read_partition_table(directory, 0)

    assert result.status == "invalid_table"
    assert result.location == location
    assert result.partitions == ()
    assert result.stop_offset == 0


# --- Spec 030: mutation tests ------------------------------------------------

import logging  # noqa: E402

import pytest  # noqa: E402

from cmd_partitionscout.partition_table import _InvalidChainLink, _read_next_sector_offset  # noqa: E402


@pytest.mark.parametrize(("raw", "name"), [
    (b"AB " + b"\x00" * 13, "AB "),              # a space at the end stays
    (b"AB" + b"\x00" * 14, "AB"),                # $00 padding is removed at the end only
    (b"\x00AB" + b"\xa0" * 13, "\x00AB"),        # ... not at the start
    (b"BOX" + b"\xa0" * 13, "BOX"),              # an X at the end stays (padding $A0)
    (b"BOX" + b"\x00" * 13, "BOX"),              # ... and with padding $00
    (b"AB" + b"\x00" * 6 + b"\xa0" * 8, "AB"),   # $00 before $A0
])
def test_petascii_removes_only_the_padding_at_the_end(raw: bytes, name: str) -> None:
    assert decode_petascii(raw) == name


def test_petascii_keeps_bytes_behind_the_shifted_letters_as_latin_1() -> None:
    # $DB follows the shifted letters $C1-$DA and is not turned into lower case.
    assert decode_petascii(bytes([0xC0, 0xDB, 0xFF]) + b"\xa0" * 13) == "ÀÛÿ"


def test_table_location_needs_only_the_two_pointer_bytes(tmp_path: Path) -> None:
    """The file may end right behind the pointer at $E6/$E7 of the configuration block."""
    cmd_hd_start = 0x400
    file_path = tmp_path / "exact.dhd"
    file_path.write_bytes(bytes(cmd_hd_start + 0x500 + 0xE8))

    location = find_partition_table_location(file_path, cmd_hd_start)

    assert location == PartitionTableLocation(cmd_hd_start, 0, cmd_hd_start)


def test_table_location_at_the_start_of_the_file(tmp_path: Path) -> None:
    """X = 0 and pointer 0: the table starts at byte 0 and is read there."""
    file_path = tmp_path / "at-zero.dhd"
    data = bytearray(0x1000)
    data[0:256] = make_table_sector([make_partition_entry(0x01, "NULL", 8, 4)])
    file_path.write_bytes(data)

    assert find_partition_table_location(file_path, 0) == PartitionTableLocation(0, 0, 0)
    result = read_partition_table(file_path, 0)
    assert result.status == "success"
    assert [(p.partition_name, p.start_scsi_blocks, p.size_scsi_blocks) for p in result.partitions] == [("NULL", 8, 4)]


def test_table_must_fit_completely_into_the_file(tmp_path: Path) -> None:
    cmd_hd_start = 0x400
    file_path = tmp_path / "table-at-end.dhd"
    data = bytearray(cmd_hd_start + 6 * 256)
    data[cmd_hd_start + 0x500 + 0xE6:cmd_hd_start + 0x500 + 0xE8] = (5).to_bytes(2, "big")
    file_path.write_bytes(data)
    assert find_partition_table_location(file_path, cmd_hd_start) == PartitionTableLocation(
        cmd_hd_start, 5, cmd_hd_start + 5 * 256)
    file_path.write_bytes(data[:-1])
    assert find_partition_table_location(file_path, cmd_hd_start) is None


def test_entry_decision_reasons_name_the_rule() -> None:
    assert entry_decision(system_entry(), 2, LOCATION).reason == "Nur Partition 0 kann die Systempartition sein."
    assert entry_decision(make_partition_entry(0xFF, "SYSTEM", 0, 0x90), 0, LOCATION).reason == (
        "Die Systempartition beginnt nicht am Anfang der CMD-HD.")


@pytest.mark.parametrize("entry", [
    _deleted_entry("A", 0, 0),                    # name only in its first byte
    _deleted_entry("", 0x10000, 0),               # start only in its high byte
    _deleted_entry("", 0, 0x100),                 # size only in its high byte
])
def test_entry_decision_sees_every_byte_of_name_start_and_size(entry: bytes) -> None:
    assert entry_decision(entry, 3, LOCATION).kind == ENTRY_DELETED


def test_system_partition_start_uses_all_three_bytes() -> None:
    far = PartitionTableLocation(0x10000 * 512, 0, 0x10000 * 512)
    assert entry_decision(make_partition_entry(0xFF, "SYSTEM", 0x10000, 0x90), 0, far).kind == ENTRY_ACCEPTED
    assert entry_decision(make_partition_entry(0xFF, "SYSTEM", 0x10001, 0x90), 0, far).kind == ENTRY_REJECTED_SYSTEM


def test_chain_links_inside_track_1() -> None:
    assert _read_next_sector_offset(LOCATION, 0, 0xFF) is None
    assert _read_next_sector_offset(LOCATION, 1, 0) == LOCATION.table_byte_offset
    assert _read_next_sector_offset(LOCATION, 1, 31) == LOCATION.table_byte_offset + 31 * 256
    for track, sector in [(1, 32), (0, 0), (2, 1), (0, 0xFE)]:
        with pytest.raises(_InvalidChainLink):
            _read_next_sector_offset(LOCATION, track, sector)


def test_a_link_back_to_sector_0_stops_at_sector_0(tmp_path: Path) -> None:
    file_path = build_chained_image(tmp_path, "back-to-0.dhd", {0: [system_entry()]}, links={2: (1, 0)})

    result = read_partition_table(file_path, CMD_HD_START)

    assert result.status == "invalid_chain"
    assert len(result.sectors) == 3
    assert result.stop_offset == LOCATION.table_byte_offset


def test_remnant_values_use_all_bytes_of_start_and_size(tmp_path: Path) -> None:
    file_path = build_chained_image(tmp_path, "far-remnant.dhd", {
        0: [system_entry(), _deleted_entry("WEIT", 0x012345, 0xABCD)],
    })

    result = read_partition_table(file_path, CMD_HD_START)

    # In this synthetic image the table pointer of the configuration block
    # lies inside table sector 1 and shows up as remnant 15; only entry 1 counts.
    remnant = result.deleted[0]
    assert (remnant.partition_number, remnant.partition_name) == (1, "WEIT")
    assert (remnant.start_scsi_blocks, remnant.size_scsi_blocks) == (0x012345, 0xABCD)


def test_partition_values_use_all_bytes_of_start_and_size(tmp_path: Path) -> None:
    file_path = build_chained_image(tmp_path, "far-partition.dhd", {
        0: [system_entry(), make_partition_entry(0x01, "WEIT", 0x012345, 0xABCD)],
    })

    result = read_partition_table(file_path, CMD_HD_START, available_end_bytes=1 << 40)

    assert [(p.start_scsi_blocks, p.size_scsi_blocks) for p in result.partitions][1] == (0x012345, 0xABCD)


def test_log_messages_of_the_partition_table(tmp_path: Path, caplog) -> None:
    """The warnings for developers keep their exact wording."""
    file_path = build_chained_image(tmp_path, "messages.dhd", {
        0: [
            system_entry(),
            make_partition_entry(0x01, "A", 0x100, 0x20),
            make_partition_entry(0x01, "B", 0x110, 0x20),
        ],
    })
    with caplog.at_level(logging.WARNING, logger="cmd_partitionscout.partition_table"):
        read_partition_table(file_path, CMD_HD_START, available_end_bytes=0x120 * 512)
    assert [record.getMessage() for record in caplog.records] == [
        "Partition 2 reicht über das Dateiende hinaus (Ende 155648 Bytes, Dateigröße 147456 Bytes)",
        "Überlappende Partitionen erkannt: Partition 1 und Partition 2",
    ]
