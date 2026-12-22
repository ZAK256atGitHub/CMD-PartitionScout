from pathlib import Path

import pytest

from cmd_partitionscout.disk_set import (
    BEHIND_ALL_FILES,
    BEHIND_FILE_END,
    BEHIND_TABLE_END,
    MISSING_DISK,
    OUTSIDE_DRIVE_MAP,
    PlacementReason,
    FILE_MISSING,
    FURTHER_SIGNATURE,
    NO_END_MARKER,
    NOT_512_ALIGNED,
    NOT_IN_MAP,
    SHORTENED,
    DriveMap,
    DriveMapEntry,
    LunFile,
    available_end_blocks,
    build_disk_layouts,
    build_disk_segments,
    disk_display_blocks,
    find_lun_files,
    partition_placements,
    read_drive_map,
    split_partitions,
    volume_info,
)
from cmd_partitionscout.partition_layout import (
    FREE_KIND,
    MISSING_KIND,
    PARTITION_KIND,
    UNSTORED_KIND,
    UNUSED_KIND,
)
from cmd_partitionscout.partition_model import PartitionEntry
from cmd_partitionscout.partition_table import read_partition_table
from lun_fixtures import build_dhd, system, write_lun



def partition(partition_id: int, number: int, start: int, size: int, ptype: int = 0x01) -> PartitionEntry:
    return PartitionEntry(
        partition_id=partition_id,
        order=partition_id - 1,
        partition_number=number,
        is_system_partition=ptype == 0xFF,
        partition_type=ptype,
        partition_type_name="Native",
        partition_name=f"P{number}",
        start_scsi_blocks=start,
        size_scsi_blocks=size,
        raw_data=b"\x00" * 32,
    )


def lun(scsi_id: int, lun_number: int, blocks: int, extra_bytes: int = 0) -> LunFile:
    return LunFile(scsi_id, lun_number, Path(f"/x/d.s{scsi_id}{lun_number}"), blocks * 512 + extra_bytes)


DHD = LunFile(0, 0, Path("/x/d.dhd"), 100 * 512)


def describe(segments):
    return [(s.kind, s.start_blocks, s.size_blocks) for s in segments]


# --- find_lun_files ----------------------------------------------------------

def _ignores_case(folder: Path) -> bool:
    """Windows finds ``disk.S02`` under ``disk.s02``, and so does VICE there."""
    (folder / "case.probe").write_bytes(b"")
    try:
        return (folder / "CASE.probe").exists()
    finally:
        (folder / "case.probe").unlink()


def test_find_lun_files_follows_vice_naming(tmp_path: Path) -> None:
    dhd = build_dhd(tmp_path / "disk.dhd", 64)
    write_lun(dhd, 0, 1, 1024)
    write_lun(dhd, 1, 0, 512)
    write_lun(dhd, 6, 7, 512)
    write_lun(dhd, 0, 0, 512)            # .s00 is never used
    write_lun(dhd, 7, 0, 512)            # ID 7 is the host adapter
    write_lun(dhd, 0, 8, 512)            # LUN 8 does not exist
    if not _ignores_case(tmp_path):
        write_lun(dhd, 0, 2, 512, letter="S")  # wrong case for a lower-case .dhd
        (tmp_path / "DISK.s03").write_bytes(bytes(512))  # different stem

    files = find_lun_files(dhd)

    assert [(f.scsi_id, f.lun, f.path.name) for f in files] == [
        (0, 0, "disk.dhd"),
        (0, 1, "disk.s01"),
        (1, 0, "disk.s10"),
        (6, 7, "disk.s67"),
    ]
    assert files[1].size_bytes == 1024


def test_upper_case_dhd_extension_uses_upper_case_s(tmp_path: Path) -> None:
    dhd = build_dhd(tmp_path / "disk.DHD", 64)
    write_lun(dhd, 0, 1, 512, letter="S")
    if not _ignores_case(tmp_path):
        write_lun(dhd, 0, 2, 512, letter="s")

    assert [f.path.name for f in find_lun_files(dhd)] == ["disk.DHD", "disk.S01"]


# --- read_drive_map -----------------------------------------------------------

def test_read_drive_map_reads_entries_and_skips_invalid_ones(tmp_path: Path) -> None:
    dhd = build_dhd(tmp_path / "d.dhd", 64, [system()], drive_map=[
        (0, 0, 0), (0, 1, 0x012345), (7, 0, 5), (0, 9, 5), (0, 1, 99), (6, 6, 0xFFFFFF),
    ])

    assert read_drive_map(dhd, 0).entries == (
        DriveMapEntry(0, 0, 0),
        DriveMapEntry(0, 1, 0x012345),
        DriveMapEntry(6, 6, 0xFFFFFF),
    )


def test_read_drive_map_stops_at_first_end_marker(tmp_path: Path) -> None:
    dhd = build_dhd(tmp_path / "d.dhd", 64, [system()], drive_map=[(0, 0, 0), (0, 1, 100)], table_end=250)
    data = bytearray(dhd.read_bytes())
    # Slots behind the end marker are ignored, even a further $FF.
    data[0x503], data[0x504] = 0x02, 0xFF
    data[0x5AB], data[0x5AC] = 0x77, 0x99
    dhd.write_bytes(data)

    drive_map = read_drive_map(dhd, 0)
    assert drive_map == DriveMap((DriveMapEntry(0, 0, 0), DriveMapEntry(0, 1, 100)), 250, True)


def test_end_marker_in_slot_55_after_55_devices(tmp_path: Path) -> None:
    entries = [(scsi_id, lun, (scsi_id * 8 + lun) * 10) for scsi_id in range(7) for lun in range(8)][:55]
    dhd = build_dhd(tmp_path / "d.dhd", 64, [system()], drive_map=entries, table_end=600)

    drive_map = read_drive_map(dhd, 0)
    assert len(drive_map.entries) == 55
    assert (drive_map.end_block, drive_map.has_end_marker) == (600, True)


def test_drive_map_without_end_marker(tmp_path: Path) -> None:
    dhd = build_dhd(tmp_path / "d.dhd", 64, [system()], drive_map=[(0, 0, 0), (0, 1, 100)], end_marker=False)

    drive_map = read_drive_map(dhd, 0)
    assert drive_map.entries == (DriveMapEntry(0, 0, 0), DriveMapEntry(0, 1, 100))
    assert (drive_map.end_block, drive_map.has_end_marker) == (None, False)
    layouts = build_disk_layouts((DHD,), drive_map)
    assert [n.kind for n in layouts[0].notes] == [NO_END_MARKER]
    assert layouts[0].notes[0].short == "Laufwerkstabelle ohne Endmarke"
    assert "55" not in layouts[0].notes[0].detail
    assert layouts[1].owned_end_block is None  # behaves like Spec 012


def test_end_not_behind_the_highest_start_is_unusable(tmp_path: Path) -> None:
    dhd = build_dhd(tmp_path / "d.dhd", 64, [system()], drive_map=[(0, 0, 0), (0, 1, 100)], table_end=100)
    drive_map = read_drive_map(dhd, 0)
    assert (drive_map.end_block, drive_map.has_end_marker) == (None, True)
    assert build_disk_layouts((DHD,), drive_map)[0].notes == ()

    empty = build_dhd(tmp_path / "e.dhd", 64, [system()], drive_map=[], table_end=0)
    assert read_drive_map(empty, 0) == DriveMap((), None, True)


def test_read_drive_map_of_too_short_file_is_none(tmp_path: Path) -> None:
    short = tmp_path / "short.dhd"
    short.write_bytes(bytes(0x500))
    assert read_drive_map(short, 0) is None
    assert read_drive_map(tmp_path / "missing.dhd", 0) is None


def test_real_viele_luns_drive_map_has_55_entries(real_image) -> None:
    # Spec 024: the order of the drive map comes from the C64 (c64.drives).
    import real_images

    image = real_image("viele_luns")
    starts = real_images.expected_drive_starts("viele_luns")
    drive_map = read_drive_map(image.path, 384 * 512)
    assert (drive_map.end_block, drive_map.has_end_marker) == (starts[None], True)
    entries = drive_map.entries
    assert len(entries) == 55
    assert [(e.scsi_id, e.lun) for e in entries] == [tuple(d) for d in image.expected["c64"]["drives"]]
    assert all(e.start_block == starts[(e.scsi_id, e.lun)] for e in entries)
    assert all((e.scsi_id, e.lun) != (6, 7) for e in entries)


def test_real_leer_drive_map_ends_at_table_end(real_image) -> None:
    # Spec 021: HD-DOS wrote the end marker for the 32 MiB disk.
    drive_map = read_drive_map(real_image("leer").path, 384 * 512)
    assert drive_map == DriveMap((DriveMapEntry(0, 0, 0),), 65536, True)


# --- build_disk_layouts ---------------------------------------------------------

def test_layouts_take_start_from_drive_map_and_append_unlisted_files() -> None:
    files = (DHD, lun(0, 1, 50), lun(0, 3, 20))
    layouts = build_disk_layouts(files, (DriveMapEntry(0, 0, 0), DriveMapEntry(0, 1, 100)))

    assert [(l.scsi_id, l.lun, l.start_block, l.owned_end_block, l.display_blocks) for l in layouts] == [
        (0, 0, 0, 100, 100),
        (0, 1, 100, 150, 50),
        (0, 3, 150, None, 20),
    ]
    assert [n.kind for n in layouts[2].notes] == [NOT_IN_MAP]
    assert layouts[0].notes == () and layouts[1].notes == ()


def test_without_drive_map_files_are_placed_gap_free() -> None:
    layouts = build_disk_layouts((DHD, lun(0, 2, 30), lun(1, 0, 10)), None)

    assert [l.start_block for l in layouts] == [0, 100, 130]
    assert [n.kind for n in layouts[0].notes] == []
    assert all(n.kind == NOT_IN_MAP for l in layouts[1:] for n in l.notes)


def test_missing_file_in_drive_map_gets_a_row_up_to_the_next_start() -> None:
    entries = (DriveMapEntry(0, 0, 0), DriveMapEntry(0, 1, 100), DriveMapEntry(0, 2, 160))
    layouts = build_disk_layouts((DHD, lun(0, 2, 40)), entries)

    missing = layouts[1]
    assert missing.missing and missing.file_name == "d.s01"
    assert (missing.start_block, missing.display_blocks) == (100, 60)
    assert missing.notes[0].kind == FILE_MISSING
    assert missing.notes[0].short == "Datei fehlt"


def test_missing_last_disk_has_size_zero_unless_partitions_reach_into_it() -> None:
    entries = (DriveMapEntry(0, 0, 0), DriveMapEntry(0, 1, 100))
    layouts = build_disk_layouts((DHD,), entries)
    assert layouts[1].display_blocks == 0
    assert layouts[1].notes[0].short == "Datei fehlt – Größe unbekannt"

    layouts = build_disk_layouts((DHD,), entries, [partition(1, 1, 90, 40)])
    assert layouts[1].display_blocks == 30
    assert layouts[1].notes[0].short == "Datei fehlt"


def test_unlisted_file_follows_a_missing_last_entry_directly() -> None:
    """A missing file takes no blocks: an unlisted file starts at its start block (Spec 031, research R1)."""
    entries = (DriveMapEntry(0, 0, 0), DriveMapEntry(0, 1, 100))
    layouts = build_disk_layouts((DHD, lun(0, 3, 20)), entries)

    assert [(l.scsi_id, l.lun, l.start_block, l.missing) for l in layouts] == [
        (0, 0, 0, False),
        (0, 1, 100, True),
        (0, 3, 100, False),
    ]


def test_table_end_bounds_the_last_entry_and_unlisted_files_follow_it() -> None:
    drive_map = DriveMap((DriveMapEntry(0, 0, 0), DriveMapEntry(0, 1, 100)), 300, True)
    layouts = build_disk_layouts((DHD, lun(0, 1, 120), lun(0, 3, 20)), drive_map)

    assert [(l.scsi_id, l.lun, l.start_block, l.owned_end_block, l.display_blocks, l.is_last) for l in layouts] == [
        (0, 0, 0, 100, 100, False),
        (0, 1, 100, 300, 200, False),
        (0, 3, 300, None, 20, True),
    ]
    assert [n.kind for n in layouts[2].notes] == [NOT_IN_MAP]


def test_missing_last_entry_reaches_the_table_end() -> None:
    drive_map = DriveMap((DriveMapEntry(0, 0, 0), DriveMapEntry(0, 1, 100)), 160, True)
    layouts = build_disk_layouts((DHD,), drive_map)

    assert (layouts[1].owned_end_block, layouts[1].display_blocks) == (160, 60)
    assert layouts[1].notes[0].short == "Datei fehlt"
    assert describe(build_disk_segments(layouts[1], 1, ())) == [(MISSING_KIND, 0, 60)]


def test_partition_beyond_table_end_extends_the_last_disk_in_red() -> None:
    drive_map = DriveMap((DriveMapEntry(0, 0, 0), DriveMapEntry(0, 1, 100)), 150, True)
    partitions = [partition(1, 0, 0, 10, 0xFF), partition(2, 1, 120, 60)]  # ends at 180
    layouts = build_disk_layouts((DHD, lun(0, 1, 50)), drive_map, partitions)
    parts = split_partitions(layouts, partitions)

    assert layouts[1].is_last and layouts[1].display_blocks == 80
    segments = build_disk_segments(layouts[1], 1, parts[1])
    assert describe(segments) == [(FREE_KIND, 0, 20), (PARTITION_KIND, 20, 60)]
    assert segments[1].unstored_from_blocks is None
    assert segments[1].missing_from_blocks == 50
    assert segments[1].truncated


def test_shorter_and_longer_files_than_their_area() -> None:
    entries = (DriveMapEntry(0, 0, 0), DriveMapEntry(0, 1, 120), DriveMapEntry(0, 2, 150))
    layouts = build_disk_layouts((DHD, lun(0, 1, 50), lun(0, 2, 10)), entries)

    assert layouts[0].display_blocks == 120       # 20 blocks not present
    assert layouts[1].display_blocks == 50        # 20 blocks behind its area
    assert [n.kind for n in layouts[1].notes] == [SHORTENED]
    note = layouts[1].notes[0]
    assert note.short == "gekürzt eingetragen (20 Blöcke ungenutzt)"
    assert note.warning is False


def test_size_not_multiple_of_512_is_noted_and_rounded_up() -> None:
    layouts = build_disk_layouts((DHD, lun(0, 1, 2, extra_bytes=1)), None)
    assert layouts[1].file_blocks == 3
    assert NOT_512_ALIGNED in [n.kind for n in layouts[1].notes]


def test_empty_lun_file_has_no_length() -> None:
    layouts = build_disk_layouts((DHD, lun(0, 1, 0)), None)
    assert layouts[1].display_blocks == 0


def test_available_end_ignores_missing_files() -> None:
    entries = (DriveMapEntry(0, 0, 0), DriveMapEntry(0, 1, 100), DriveMapEntry(0, 2, 300))
    layouts = build_disk_layouts((DHD, lun(0, 1, 50)), entries)
    assert available_end_blocks(layouts) == 150


# --- partitions and segments -----------------------------------------------------

def test_spanning_partition_is_split_into_numbered_parts() -> None:
    files = (DHD, lun(0, 1, 50), lun(0, 2, 50))
    layouts = build_disk_layouts(files, None)
    spanning = partition(2, 1, 80, 80)  # 80..160: disks 0, 1 and 2
    parts = split_partitions(layouts, [partition(1, 0, 0, 10, 0xFF), spanning])

    assert [(p.local_start, p.size_blocks, p.part_number, p.part_count) for p in parts[0]] == [
        (0, 10, 1, 1), (80, 20, 1, 3),
    ]
    assert [(p.local_start, p.size_blocks, p.part_number) for p in parts[1]] == [(0, 50, 2)]
    assert [(p.local_start, p.size_blocks, p.part_number) for p in parts[2]] == [(0, 10, 3)]
    assert parts[1][0].disk_numbers == (0, 1, 2)
    assert volume_info(parts) == {1: (0, False), 2: (0, True)}


def test_segments_of_disks_with_and_without_partitions() -> None:
    files = (DHD, lun(0, 1, 50), lun(0, 2, 30))
    layouts = build_disk_layouts(files, None)
    parts = split_partitions(layouts, [partition(1, 0, 0, 10, 0xFF), partition(2, 1, 80, 50)])

    first = build_disk_segments(layouts[0], 0, parts[0])
    assert describe(first) == [(PARTITION_KIND, 0, 10), (FREE_KIND, 10, 70), (PARTITION_KIND, 80, 20)]
    assert first[1].key == ("free", 0, 10)
    second = build_disk_segments(layouts[1], 1, parts[1])
    assert describe(second) == [(PARTITION_KIND, 0, 30), (FREE_KIND, 30, 20)]
    assert second[0].part_number == 2 and second[0].part_count == 2
    assert second[0].key == first[2].key == ("partition", 2)
    third = build_disk_segments(layouts[2], 2, parts[2])
    assert describe(third) == [(FREE_KIND, 0, 30)]
    assert third[0].key == ("free", 2, 0)


def test_missing_area_and_overlay_behind_file_end() -> None:
    entries = (DriveMapEntry(0, 0, 0), DriveMapEntry(0, 1, 150))
    layouts = build_disk_layouts((DHD, lun(0, 1, 10)), entries, [partition(2, 1, 140, 40)])
    parts = split_partitions(layouts, [partition(1, 0, 0, 10, 0xFF), partition(2, 1, 140, 40)])

    first = build_disk_segments(layouts[0], 0, parts[0])
    # Spec 013: behind the end of an existing file the area is "not stored".
    assert describe(first) == [
        (PARTITION_KIND, 0, 10), (FREE_KIND, 10, 90), (UNSTORED_KIND, 100, 40), (PARTITION_KIND, 140, 10),
    ]
    assert first[3].unstored_from_blocks == 140 and first[3].missing_from_blocks is None
    assert first[3].unstored_blocks == 10 and first[3].truncated
    # The last disk is extended to the partition end; the part behind the
    # file is overlaid as "not present".
    last = build_disk_segments(layouts[1], 1, parts[1])
    assert layouts[1].display_blocks == 30
    assert describe(last) == [(PARTITION_KIND, 0, 30)]
    assert last[0].missing_from_blocks == 10
    assert last[0].missing_blocks == 20
    assert last[0].unstored_from_blocks is None


def test_partition_part_with_grey_and_red_overlay() -> None:
    drive_map = DriveMap((DriveMapEntry(0, 0, 0),), 150, True)
    partitions = [partition(1, 0, 0, 10, 0xFF), partition(2, 1, 80, 100)]  # 80..180
    layouts = build_disk_layouts((DHD,), drive_map, partitions)
    segments = build_disk_segments(layouts[0], 0, split_partitions(layouts, partitions)[0])

    assert describe(segments) == [(PARTITION_KIND, 0, 10), (FREE_KIND, 10, 70), (PARTITION_KIND, 80, 100)]
    big = segments[2]
    assert (big.unstored_from_blocks, big.unstored_blocks) == (100, 50)
    assert (big.missing_from_blocks, big.missing_blocks) == (150, 30)


def test_longer_file_gets_unused_segment() -> None:
    entries = (DriveMapEntry(0, 0, 0), DriveMapEntry(0, 1, 60))
    layouts = build_disk_layouts((DHD, lun(0, 1, 10)), entries)
    segments = build_disk_segments(layouts[0], 0, ())
    assert describe(segments) == [(FREE_KIND, 0, 60), (UNUSED_KIND, 60, 40)]
    assert segments[1].is_unused and segments[1].compressed  # 40 % > 25 %
    assert [(n.kind, n.short, n.warning) for n in layouts[0].notes] == [
        (SHORTENED, "gekürzt eingetragen (40 Blöcke ungenutzt)", False)
    ]


def test_missing_file_row_is_entirely_not_present() -> None:
    entries = (DriveMapEntry(0, 0, 0), DriveMapEntry(0, 1, 100), DriveMapEntry(0, 2, 180))
    layouts = build_disk_layouts((DHD, lun(0, 2, 10)), entries)
    assert describe(build_disk_segments(layouts[1], 1, ())) == [(MISSING_KIND, 0, 80)]


def test_bad_drive_map_does_not_raise() -> None:
    entries = (DriveMapEntry(0, 0, 0), DriveMapEntry(0, 1, 50), DriveMapEntry(0, 2, 20))
    layouts = build_disk_layouts((DHD, lun(0, 1, 10), lun(0, 2, 10)), entries, [partition(1, 1, 0, 500)])
    for index, layout in enumerate(layouts):
        build_disk_segments(layout, index, split_partitions(layouts, [partition(1, 1, 0, 500)])[index])


# --- whole files ----------------------------------------------------------------

def test_synthetic_set_end_to_end(tmp_path: Path) -> None:
    dhd = build_dhd(
        tmp_path / "set.dhd", 200,
        [system(), (0x01, "BIG", 144, 156)],
        drive_map=[(0, 0, 0), (0, 1, 200)],
    )
    write_lun(dhd, 0, 1, 100 * 512)
    files = find_lun_files(dhd)
    drive_map = read_drive_map(dhd, 0)
    result = read_partition_table(dhd, 0, available_end_bytes=available_end_blocks(
        build_disk_layouts(files, drive_map)) * 512)
    assert result.status == "success"
    assert not result.partitions[1].extends_beyond_file_end

    layouts = build_disk_layouts(files, drive_map, result.partitions)
    parts = split_partitions(layouts, result.partitions)
    assert [(p.size_blocks, p.part_number, p.part_count) for p in parts[1]] == [(100, 2, 2)]


def test_real_viele_luns_set_has_56_disks(real_image) -> None:
    """Spec 024 FR-011a (replaces the skip for test_data/drive56/)."""
    import real_images

    image = real_image("viele_luns")
    files = find_lun_files(image.path)
    layouts = build_disk_layouts(files, read_drive_map(image.path, 384 * 512))
    starts = real_images.expected_drive_starts("viele_luns")

    assert len(layouts) == 56
    # Current state: the display orders by ID/LUN, not by the location on the disk
    # (open point „Sortierung der Laufwerke in der grafischen Anzeige“).
    assert [(l.scsi_id, l.lun) for l in layouts][:3] == [(0, 0), (0, 1), (0, 2)]
    for layout in layouts:
        assert layout.start_block == starts[(layout.scsi_id, layout.lun)], (layout.scsi_id, layout.lun)
    flagged = [(l.scsi_id, l.lun) for l in layouts if l.notes]
    assert flagged == [(6, 7)]
    assert layouts[-1].notes[0].short == "nicht in Laufwerkstabelle"
    assert all(l.display_blocks == l.file_blocks for l in layouts)
    # Spec 013 SC-002: s67 follows the table end, nothing is "not stored".
    assert layouts[-1].start_block == starts[None]
    for index, layout in enumerate(layouts):
        assert all(not s.is_unstored for s in build_disk_segments(layout, index, ()))


def test_real_viele_luns_dhd_alone_has_a_sized_last_row(real_dhd_alone) -> None:
    # Spec 013 SC-001: without LUN files the last disk (6/6 in ID/LUN order) gets
    # its size from the next table entry, i.e. 120832 - 8192 blocks.
    dhd = real_dhd_alone("viele_luns")
    layouts = build_disk_layouts(find_lun_files(dhd), read_drive_map(dhd, 384 * 512))

    assert len(layouts) == 55
    assert sum(1 for l in layouts if l.missing) == 54
    last = layouts[-1]
    assert (last.scsi_id, last.lun, last.display_blocks) == (6, 6, 112640)
    assert last.notes[0].short == "Datei fehlt"
    assert describe(build_disk_segments(last, 54, ())) == [(MISSING_KIND, 0, 112640)]


# --- 1-block gaps (Spec 013 US3) -------------------------------------------------

def test_one_block_gap_is_tolerated() -> None:
    drive_map = DriveMap((DriveMapEntry(0, 0, 0), DriveMapEntry(0, 1, 101)), 152, True)
    layouts = build_disk_layouts((DHD, lun(0, 1, 50)), drive_map)

    assert [(l.gap_tolerated, l.display_blocks, l.notes) for l in layouts] == [(True, 100, ()), (True, 50, ())]
    assert describe(build_disk_segments(layouts[0], 0, ())) == [(FREE_KIND, 0, 100)]
    assert describe(build_disk_segments(layouts[1], 1, ())) == [(FREE_KIND, 0, 50)]


def test_two_block_gap_is_not_stored() -> None:
    drive_map = DriveMap((DriveMapEntry(0, 0, 0), DriveMapEntry(0, 1, 102)), 152, True)
    layouts = build_disk_layouts((DHD, lun(0, 1, 50)), drive_map)

    assert not layouts[0].gap_tolerated
    assert describe(build_disk_segments(layouts[0], 0, ())) == [(FREE_KIND, 0, 100), (UNSTORED_KIND, 100, 2)]


def test_one_block_too_long_is_shortened_too() -> None:
    drive_map = DriveMap((DriveMapEntry(0, 0, 0), DriveMapEntry(0, 1, 99)), 200, True)
    layouts = build_disk_layouts((DHD, lun(0, 1, 50)), drive_map)
    assert [(n.kind, n.short, n.warning) for n in layouts[0].notes] == [
        (SHORTENED, "gekürzt eingetragen (1 Block ungenutzt)", False)
    ]
    assert describe(build_disk_segments(layouts[0], 0, ()))[-1] == (UNUSED_KIND, 99, 1)


# --- shortened disks (Spec 015) ------------------------------------------------

def test_last_disk_shortened_by_end_marker_without_partition() -> None:
    drive_map = DriveMap((DriveMapEntry(0, 0, 0),), 60, True)
    partitions = [partition(1, 0, 0, 10, 0xFF)]
    layouts = build_disk_layouts((DHD,), drive_map, partitions)
    segments = build_disk_segments(layouts[0], 0, split_partitions(layouts, partitions)[0])

    assert describe(segments) == [(PARTITION_KIND, 0, 10), (FREE_KIND, 10, 50), (UNUSED_KIND, 60, 40)]
    assert not any(s.truncated for s in segments)
    assert [(n.kind, n.warning) for n in layouts[0].notes] == [(SHORTENED, False)]


def test_area_of_length_zero_makes_the_whole_file_unused() -> None:
    entries = (DriveMapEntry(0, 0, 0), DriveMapEntry(0, 1, 0), DriveMapEntry(0, 2, 200))
    layouts = build_disk_layouts((DHD, lun(0, 1, 50), lun(0, 2, 10)), entries)
    first = next(layout for layout in layouts if (layout.scsi_id, layout.lun) == (0, 0))
    segments = build_disk_segments(first, 0, ())

    assert describe(segments) == [(UNUSED_KIND, 0, 100)]
    assert all(s.size_blocks >= 0 for s in segments)
    assert not segments[0].compressed
    assert first.notes[0].short == "gekürzt eingetragen (100 Blöcke ungenutzt)"


def test_partition_behind_end_marker_inside_file_is_warned() -> None:
    drive_map = DriveMap((DriveMapEntry(0, 0, 0),), 60, True)
    partitions = [partition(1, 0, 0, 10, 0xFF), partition(2, 1, 50, 30)]  # 50..80
    layouts = build_disk_layouts((DHD,), drive_map, partitions)
    segments = build_disk_segments(layouts[0], 0, split_partitions(layouts, partitions)[0])

    assert describe(segments) == [
        (PARTITION_KIND, 0, 10), (FREE_KIND, 10, 40), (PARTITION_KIND, 50, 30), (UNUSED_KIND, 80, 20)
    ]
    part = segments[2]
    assert (part.unused_from_blocks, part.unused_blocks) == (60, 20)
    assert part.missing_from_blocks is None and part.unstored_from_blocks is None
    assert part.truncated
    assert not segments[0].truncated


def test_partition_behind_end_marker_and_file_end() -> None:
    drive_map = DriveMap((DriveMapEntry(0, 0, 0),), 60, True)
    partitions = [partition(1, 0, 0, 10, 0xFF), partition(2, 1, 50, 80)]  # 50..130
    layouts = build_disk_layouts((DHD,), drive_map, partitions)
    segments = build_disk_segments(layouts[0], 0, split_partitions(layouts, partitions)[0])

    part = segments[-1]
    assert describe([part]) == [(PARTITION_KIND, 50, 80)]
    assert (part.unused_from_blocks, part.unused_blocks) == (60, 40)
    assert (part.missing_from_blocks, part.missing_blocks) == (100, 30)
    assert part.truncated


def test_large_unused_area_is_shortened_to_a_quarter() -> None:
    big = LunFile(0, 0, Path("/x/d.dhd"), 10_000 * 512)
    drive_map = DriveMap((DriveMapEntry(0, 0, 0),), 1000, True)
    layouts = build_disk_layouts((big,), drive_map)
    segments = build_disk_segments(layouts[0], 0, ())

    assert describe(segments) == [(FREE_KIND, 0, 1000), (UNUSED_KIND, 1000, 9000)]
    assert segments[1].compressed
    assert segments[1].weight == pytest.approx(1000 / 3)
    assert disk_display_blocks(layouts[0], segments) == 1333


def test_partition_in_the_gap_block_is_drawn_normally() -> None:
    drive_map = DriveMap((DriveMapEntry(0, 0, 0), DriveMapEntry(0, 1, 101)), 152, True)
    partitions = [partition(1, 0, 0, 10, 0xFF), partition(2, 1, 90, 11)]  # 90..101 covers block 100
    layouts = build_disk_layouts((DHD, lun(0, 1, 50)), drive_map, partitions)

    assert not layouts[0].gap_tolerated and layouts[0].display_blocks == 101
    segments = build_disk_segments(layouts[0], 0, split_partitions(layouts, partitions)[0])
    assert describe(segments)[-1] == (PARTITION_KIND, 90, 11)
    assert segments[-1].unstored_from_blocks == 100 and segments[-1].truncated


@pytest.mark.parametrize("overhang", [1, 40, 9000])
def test_overhang_of_a_middle_disk_is_unused_and_never_an_overlap(overhang: int) -> None:
    """Spec 015 SC-001: 1, 40 and 9000 blocks behind the area of a middle disk."""
    area = 100
    middle = LunFile(0, 1, Path("/x/d.s01"), (area + overhang) * 512)
    drive_map = DriveMap((DriveMapEntry(0, 0, 0), DriveMapEntry(0, 1, 100), DriveMapEntry(0, 2, 200)), 300, True)
    layouts = build_disk_layouts((DHD, middle, lun(0, 2, 100)), drive_map)
    disk = layouts[1]

    unit = "Block" if overhang == 1 else "Blöcke"
    assert [(n.kind, n.short, n.warning) for n in disk.notes] == [
        (SHORTENED, f"gekürzt eingetragen ({overhang} {unit} ungenutzt)", False)
    ]
    assert describe(build_disk_segments(disk, 1, ()))[-1] == (UNUSED_KIND, area, overhang)
    # The following disk keeps its own start; nothing is marked as overlapping.
    assert layouts[2].start_block == 200
    assert all("überlappt" not in n.short for layout in layouts for n in layout.notes)


# --- shortening (Spec 013 FR-012) -----------------------------------------------

def test_large_unstored_area_is_shortened_to_a_quarter() -> None:
    drive_map = DriveMap((DriveMapEntry(0, 0, 0),), 10_000, True)
    layouts = build_disk_layouts((DHD,), drive_map)
    segments = build_disk_segments(layouts[0], 0, ())

    assert describe(segments) == [(FREE_KIND, 0, 100), (UNSTORED_KIND, 100, 9900)]
    assert segments[1].compressed
    assert segments[1].weight == pytest.approx(100 / 3)
    assert disk_display_blocks(layouts[0], segments) == 133


def test_real_hinter_dateiende_layout(real_image) -> None:
    # Spec 021: 1 MiB file, 8 MiB disk; partition 2 (656 + 1600 blocks) ends behind the file.
    path = real_image("hinter_dateiende").path
    drive_map = read_drive_map(path, 384 * 512)
    files = find_lun_files(path)
    result = read_partition_table(path, 384 * 512, available_end_bytes=available_end_blocks(
        build_disk_layouts(files, drive_map)) * 512)
    layouts = build_disk_layouts(files, drive_map, result.partitions)
    assert len(layouts) == 1 and layouts[0].owned_end_block == 16384
    segments = build_disk_segments(layouts[0], 0, split_partitions(layouts, result.partitions)[0])

    unstored = [s for s in segments if s.is_unstored]
    assert [(s.start_blocks, s.size_blocks) for s in unstored] == [(2256, 16384 - 2256)]
    total = sum(s.weight for s in segments)
    assert unstored[0].weight / total == pytest.approx(0.25)
    last = [s for s in segments if s.partition is not None and s.partition.partition_number == 2][0]
    assert last.truncated and last.unstored_from_blocks == 2048 and last.missing_from_blocks is None


# --- Spec 026: further signatures -------------------------------------------

def test_further_signature_note_on_the_dhd_file() -> None:
    drive_map = DriveMap((DriveMapEntry(0, 0, 0), DriveMapEntry(0, 1, 100)), None, False)
    files = (DHD, LunFile(0, 1, Path("/x/d.s01"), 50 * 512))

    layouts = build_disk_layouts(files, drive_map, further_signatures=(4096,))

    assert [n.kind for n in layouts[0].notes] == [NO_END_MARKER, FURTHER_SIGNATURE]
    note = layouts[0].notes[-1]
    assert note.short == "weitere Signatur"
    assert note.detail == ("Weitere CMD-HD-Signatur bei X = 4096 (Datei $2005F0); "
                           "HD-DOS benutzt sie nicht, es nimmt die erste ab X = 0.")
    assert note.warning is True
    assert layouts[1].notes == build_disk_layouts(files, drive_map)[1].notes


def test_one_note_per_further_signature() -> None:
    layouts = build_disk_layouts((DHD,), None, further_signatures=(4096, 8064))

    assert [n.detail.split(" (")[0] for n in layouts[0].notes] == [
        "Weitere CMD-HD-Signatur bei X = 4096",
        "Weitere CMD-HD-Signatur bei X = 8064",
    ]


def test_no_further_signatures_no_note() -> None:
    assert build_disk_layouts((DHD,), None)[0].notes == ()


# --- Spec 028: placement reasons per partition ------------------------------

def placements_for(files, drive_map, partitions):
    layouts = build_disk_layouts(files, drive_map, partitions)
    parts = split_partitions(layouts, partitions)
    return layouts, parts, partition_placements(layouts, parts)


def file(name: str, scsi_id: int, lun_number: int, blocks: int) -> LunFile:
    return LunFile(scsi_id, lun_number, Path(f"/x/{name}"), blocks * 512)


def test_placements_are_empty_without_partitions() -> None:
    layouts = build_disk_layouts((DHD,), None)
    assert partition_placements(layouts, {}) == {}
    assert placements_for((DHD,), None, [])[2] == {}


def test_reason_texts() -> None:
    assert PlacementReason(BEHIND_FILE_END, 100, ("d.dhd",)).text == \
        "Sie reicht über das Ende der Datei d.dhd hinaus (ab Block 100)."
    assert PlacementReason(BEHIND_FILE_END, 100, ("d.dhd", "d.s01")).text == \
        "Sie reicht über das Ende der Dateien d.dhd, d.s01 hinaus (ab Block 100)."
    assert PlacementReason(MISSING_DISK, 100, ("d.s01",)).text == \
        "Sie liegt ab Block 100 auf dem fehlenden Datenträger d.s01."
    assert PlacementReason(MISSING_DISK, 100, ("d.s01", "d.s02")).text == \
        "Sie liegt ab Block 100 auf den fehlenden Datenträgern d.s01, d.s02."
    assert PlacementReason(OUTSIDE_DRIVE_MAP, 100, ("d.s10",)).text == (
        "Sie liegt ab Block 100 auf d.s10, der nicht in der Laufwerkstabelle steht; "
        "HD-DOS erreicht diesen Teil nicht.")
    assert PlacementReason(OUTSIDE_DRIVE_MAP, 100, ("d.s10", "d.s11")).text == (
        "Sie liegt ab Block 100 auf d.s10, d.s11, die nicht in der Laufwerkstabelle stehen; "
        "HD-DOS erreicht diesen Teil nicht.")
    assert PlacementReason(BEHIND_TABLE_END, 100).text == (
        "Sie reicht über das Ende der Laufwerkstabelle hinaus (ab Block 100); HD-DOS erreicht diesen Teil nicht.")
    assert PlacementReason(BEHIND_ALL_FILES, 100).text == \
        "Sie reicht über das Ende der vorhandenen Dateien hinaus (ab Block 100)."


def test_behind_the_end_of_a_shortened_file_in_the_middle() -> None:
    # US1: the DHD file (100 blocks) owns 0–200; the partition ends at 150 inside that area.
    drive_map = DriveMap((DriveMapEntry(0, 0, 0), DriveMapEntry(0, 1, 200)), 300)
    files = (DHD, lun(0, 1, 100))
    _, _, placements = placements_for(files, drive_map, [partition(1, 1, 50, 100), partition(2, 2, 210, 50)])
    assert placements == {1: (PlacementReason(BEHIND_FILE_END, 100, ("d.dhd",)),)}


def test_behind_all_files_without_end_marker() -> None:
    drive_map = DriveMap((DriveMapEntry(0, 0, 0),), None, False)
    _, _, placements = placements_for((DHD,), drive_map, [partition(1, 1, 50, 100)])
    assert placements == {1: (PlacementReason(BEHIND_ALL_FILES, 100),)}


def test_no_reasons_for_empty_partitions_gaps_and_partial_blocks() -> None:
    # Size 0, the tolerated 1-block gap behind a file and a partial last block are no reasons.
    drive_map = DriveMap((DriveMapEntry(0, 0, 0), DriveMapEntry(0, 1, 200)), 300)
    files = (file("d.dhd", 0, 0, 199), LunFile(0, 1, Path("/x/d.s01"), 100 * 512 - 100))
    _, _, placements = placements_for(files, drive_map, [
        partition(1, 1, 10, 0), partition(2, 2, 20, 179), partition(3, 3, 200, 100)])
    assert placements == {}


def test_missing_disk_in_the_middle_and_at_the_end() -> None:
    # US2: the same reason wherever the missing disk stands in the drive map.
    drive_map = DriveMap((DriveMapEntry(0, 0, 0), DriveMapEntry(0, 1, 100), DriveMapEntry(1, 0, 200)), 300)
    _, _, middle = placements_for((DHD, lun(1, 0, 100)), drive_map, [partition(1, 1, 50, 200)])
    assert middle == {1: (PlacementReason(MISSING_DISK, 100, ("d.s01",)),)}
    _, _, end = placements_for((DHD, lun(0, 1, 100)), drive_map, [partition(1, 1, 150, 110)])
    assert end == {1: (PlacementReason(MISSING_DISK, 200, ("d.s10",)),)}


def test_neighbouring_missing_disks_are_merged() -> None:
    drive_map = DriveMap((DriveMapEntry(0, 0, 0), DriveMapEntry(0, 1, 100), DriveMapEntry(0, 2, 200),
                          DriveMapEntry(1, 0, 300)), 400)
    _, _, placements = placements_for((DHD, lun(1, 0, 100)), drive_map, [partition(1, 1, 50, 300)])
    assert placements == {1: (PlacementReason(MISSING_DISK, 100, ("d.s01", "d.s02")),)}
    assert placements[1][0].text == "Sie liegt ab Block 100 auf den fehlenden Datenträgern d.s01, d.s02."


def test_disk_outside_the_drive_map_is_unreachable_and_framed() -> None:
    # US3: .s10 has no entry and is placed behind the table end (100).
    drive_map = DriveMap((DriveMapEntry(0, 0, 0),), 100)
    layouts, parts, placements = placements_for((DHD, lun(1, 0, 100)), drive_map, [partition(1, 1, 50, 100)])
    assert placements == {1: (PlacementReason(OUTSIDE_DRIVE_MAP, 100, ("d.s10",)),)}
    on_dhd = [s for s in build_disk_segments(layouts[0], 0, parts[0]) if s.partition is not None]
    on_s10 = [s for s in build_disk_segments(layouts[1], 1, parts[1]) if s.partition is not None]
    assert not on_dhd[0].truncated
    assert on_s10[0].truncated


def test_behind_the_table_end_inside_the_last_file() -> None:
    # "nicht genutzt": the DHD file (150 blocks) is entered with 100 blocks only.
    drive_map = DriveMap((DriveMapEntry(0, 0, 0),), 100)
    _, _, placements = placements_for((file("d.dhd", 0, 0, 150),), drive_map, [partition(1, 1, 50, 90)])
    assert placements == {1: (PlacementReason(BEHIND_TABLE_END, 100),)}


def test_several_reasons_are_sorted_by_block() -> None:
    # File 80 blocks, area 0–100 (end known): first "not stored", then behind the table end.
    drive_map = DriveMap((DriveMapEntry(0, 0, 0),), 100)
    _, _, placements = placements_for((file("d.dhd", 0, 0, 80),), drive_map, [partition(1, 1, 50, 100)])
    assert placements == {1: (PlacementReason(BEHIND_FILE_END, 80, ("d.dhd",)),
                              PlacementReason(BEHIND_TABLE_END, 100))}


def test_overlapping_partitions_keep_their_own_reasons() -> None:
    # The graphic clamps partition 2 to the end of partition 1; its reason must not vanish.
    drive_map = DriveMap((DriveMapEntry(0, 0, 0),), 400)
    _, _, placements = placements_for((DHD,), drive_map, [partition(1, 1, 10, 300), partition(2, 2, 150, 50)])
    assert set(placements) == {1, 2}
    assert placements[2] == (PlacementReason(BEHIND_FILE_END, 150, ("d.dhd",)),)


def test_segments_carry_the_sentences_of_their_partition() -> None:
    drive_map = DriveMap((DriveMapEntry(0, 0, 0), DriveMapEntry(0, 1, 200)), 300)
    layouts, parts, placements = placements_for((DHD, lun(0, 1, 100)), drive_map, [partition(1, 1, 50, 100)])
    with_notes = [s for s in build_disk_segments(layouts[0], 0, parts[0], placements) if s.partition is not None]
    without = [s for s in build_disk_segments(layouts[0], 0, parts[0]) if s.partition is not None]
    assert with_notes[0].placement_notes == ("Sie reicht über das Ende der Datei d.dhd hinaus (ab Block 100).",)
    assert without[0].placement_notes == ()


def test_real_placements(real_image, real_set_copy) -> None:
    from test_analysis_log import analyse

    def named(path):
        _, sources = analyse(path)
        names = {p.partition_id: p.partition_name for p in sources["table"].partitions}
        return {names[pid]: reasons for pid, reasons in sources["placements"].items()}

    assert named(real_image("hinter_dateiende").path) == {
        "D81": (PlacementReason(BEHIND_FILE_END, 2048, ("hinter_dateiende.dhd",)),)}
    assert named(real_image("luns_grenze").path) == {}
    assert named(real_image("luns_entfernt").path) == {
        "ZWEITE": (PlacementReason(OUTSIDE_DRIVE_MAP, 12288, ("luns_entfernt.s10",)),),
        "D41": (PlacementReason(OUTSIDE_DRIVE_MAP, 14416, ("luns_entfernt.s10",)),)}
    path = real_set_copy("luns_entfernt")
    (path.parent / "luns_entfernt.s10").unlink()
    assert named(path) == {"ZWEITE": (PlacementReason(BEHIND_TABLE_END, 12288),),
                           "D41": (PlacementReason(BEHIND_TABLE_END, 14416),)}
    path = real_set_copy("luns_grenze")
    (path.parent / "luns_grenze.s01").unlink()
    assert named(path) == {"ZWEITE": (PlacementReason(MISSING_DISK, 14336, ("luns_grenze.s01",)),),
                           "D41": (PlacementReason(MISSING_DISK, 14416, ("luns_grenze.s01",)),)}


def test_real_tooltip_without_s10_uses_both_block_counts(real_set_copy) -> None:
    # Spec 028 (Nachtrag): screenshot case – ZWEITE on luns_entfernt.s01 without .s10.
    from cmd_partitionscout.partition_layout import segment_tooltip
    from test_analysis_log import analyse

    path = real_set_copy("luns_entfernt")
    (path.parent / "luns_entfernt.s10").unlink()
    _, sources = analyse(path)
    layouts, parts = sources["layouts"], sources["parts"]
    segments = build_disk_segments(layouts[1], 1, parts[1], sources["placements"])
    zweite = next(s for s in segments if s.partition is not None and s.partition.partition_name == "ZWEITE")
    lines = segment_tooltip(zweite).split("\n")
    assert "Nicht vorhanden ab Block 12288 (Block 4096 auf luns_entfernt.s01) (2128 Blöcke, 1.0 MB)" in lines
    assert lines[-1] == ("⚠ Sie reicht über das Ende der Laufwerkstabelle hinaus (ab Block 12288); "
                         "HD-DOS erreicht diesen Teil nicht.")


# --- Spec 029: former area of a remnant ----------------------------------

from cmd_partitionscout.disk_set import deleted_ranges  # noqa: E402
from cmd_partitionscout.partition_model import DeletedEntry  # noqa: E402


def remnant(number: int, start: int, size: int) -> DeletedEntry:
    return DeletedEntry(number, f"R{number}", start, size, 0, bytes(32))


TWO_DISKS = build_disk_layouts((DHD, lun(0, 1, 50)), (DriveMapEntry(0, 0, 0), DriveMapEntry(0, 1, 100)))


def test_deleted_range_on_one_disk() -> None:
    """T021: local range, end exclusive."""
    assert deleted_ranges(TWO_DISKS, remnant(3, 20, 30)) == {0: (20, 50)}
    assert deleted_ranges(TWO_DISKS, remnant(3, 110, 10)) == {1: (10, 20)}


def test_deleted_range_across_a_disk_boundary() -> None:
    """T021: same parts as ``split_partitions`` for a partition with the same values."""
    ranges = deleted_ranges(TWO_DISKS, remnant(1, 90, 30))
    assert ranges == {0: (90, 100), 1: (0, 20)}
    parts = split_partitions(TWO_DISKS, [partition(1, 1, 90, 30)])
    assert ranges == {index: (p.local_start, p.local_start + p.size_blocks)
                      for index, disk_parts in parts.items() for p in disk_parts}


def test_deleted_range_behind_all_disks_goes_to_the_last_disk_and_size_zero_to_none() -> None:
    """T021: as with partitions, the last disk takes everything behind it; size 0 → no range."""
    assert deleted_ranges(TWO_DISKS, remnant(5, 400, 10)) == {1: (300, 310)}
    assert deleted_ranges(TWO_DISKS, remnant(5, 20, 0)) == {}


def test_deleted_range_of_luns_loeschen_crosses_the_dhd(real_image) -> None:
    """T021: remnant 1 GRENZE (528, 8192) reaches beyond the DHD file."""
    image = real_image("luns_loeschen")
    files = find_lun_files(image.path)
    drive_map = read_drive_map(image.path, 384 * 512)
    table = read_partition_table(image.path, 384 * 512)
    layouts = build_disk_layouts(files, drive_map, table.partitions)
    ranges = deleted_ranges(layouts, table.deleted[0])
    assert len(ranges) == 2
    assert sum(end - start for start, end in ranges.values()) == 8192


# --- missing or unreadable files -------------------------------------------------

def test_lun_file_name_of_id_0_lun_0_is_the_dhd_file() -> None:
    from cmd_partitionscout.disk_set import lun_file_name

    assert lun_file_name(Path("/x/disk.dhd"), 0, 0) == "disk.dhd"
    assert lun_file_name(Path("/x/disk.dhd"), 2, 3) == "disk.s23"


def test_find_lun_files_of_a_missing_dhd_file_still_lists_it_with_size_zero(tmp_path: Path) -> None:
    dhd = tmp_path / "gone.dhd"
    write_lun(dhd, 0, 1, 512)

    files = find_lun_files(dhd)

    assert [(f.scsi_id, f.lun, f.path.name, f.size_bytes) for f in files] == [
        (0, 0, "gone.dhd", 0),
        (0, 1, "gone.s01", 512),
    ]


def test_read_drive_map_of_an_unreadable_file_is_none(tmp_path: Path, monkeypatch) -> None:
    dhd = build_dhd(tmp_path / "d.dhd", 64, [system()])

    def failing_open(self, *args, **kwargs):
        raise PermissionError("denied")

    monkeypatch.setattr(Path, "open", failing_open)

    assert read_drive_map(dhd, 0) is None


def test_read_drive_map_with_negative_start_is_none(tmp_path: Path) -> None:
    dhd = build_dhd(tmp_path / "d.dhd", 64, [system()])

    assert read_drive_map(dhd, -512) is None


def test_no_files_give_no_layouts() -> None:
    assert build_disk_layouts([], None) == ()


# --- Spec 030: mutation tests ------------------------------------------------

from cmd_partitionscout.disk_set import _outside_drive_map, lun_suffix_letter  # noqa: E402


@pytest.mark.parametrize(("name", "letter"), [
    ("d.dhd", "s"), ("d.DHD", "S"), ("d.D", "S"), ("d.d", "s"), ("d.", "s"), ("d", "s"),
])
def test_lun_suffix_letter_looks_at_the_first_letter_of_the_extension(name: str, letter: str) -> None:
    assert lun_suffix_letter(Path(name)) == letter


def test_find_lun_files_skips_a_folder_and_goes_on(tmp_path: Path) -> None:
    dhd = build_dhd(tmp_path / "disk.dhd", 64)
    (tmp_path / "disk.s01").mkdir()
    write_lun(dhd, 0, 2, 512)
    assert [(f.scsi_id, f.lun) for f in find_lun_files(dhd)] == [(0, 0), (0, 2)]


def test_read_drive_map_needs_exactly_the_whole_table(tmp_path: Path) -> None:
    dhd = build_dhd(tmp_path / "d.dhd", 64, [system()], drive_map=[(0, 0, 0), (0, 1, 100)], table_end=250)
    data = dhd.read_bytes()
    dhd.write_bytes(data[:0x600])
    assert read_drive_map(dhd, 0) == DriveMap((DriveMapEntry(0, 0, 0), DriveMapEntry(0, 1, 100)), 250, True)
    dhd.write_bytes(data[:0x5FF])
    assert read_drive_map(dhd, 0) is None


def test_read_drive_map_at_start_zero_and_behind(tmp_path: Path) -> None:
    dhd = build_dhd(tmp_path / "d.dhd", 64, [system()], drive_map=[(0, 0, 0)], table_end=10)
    data = dhd.read_bytes()
    assert read_drive_map(dhd, 0) == DriveMap((DriveMapEntry(0, 0, 0),), 10, True)
    shifted = tmp_path / "shifted.dhd"
    shifted.write_bytes(bytes(512) + data)
    assert read_drive_map(shifted, 512) == DriveMap((DriveMapEntry(0, 0, 0),), 10, True)


def test_slot_55_never_holds_a_device(tmp_path: Path) -> None:
    devices = [((scsi_id << 4) | lun, (scsi_id * 8 + lun) * 10) for scsi_id in range(7) for lun in range(8)]
    # Slots 0-54 hold 55 devices, slot 55 a further valid device instead of $FF.
    dhd = build_dhd(tmp_path / "d.dhd", 64, [system()], raw_slots=devices[:56])
    drive_map = read_drive_map(dhd, 0)
    assert len(drive_map.entries) == 55
    assert (6, 7) not in {(e.scsi_id, e.lun) for e in drive_map.entries}
    assert (drive_map.end_block, drive_map.has_end_marker) == (None, False)


def test_end_marker_without_entries_keeps_an_end_above_zero(tmp_path: Path) -> None:
    dhd = build_dhd(tmp_path / "d.dhd", 64, [system()], drive_map=[], table_end=1)
    assert read_drive_map(dhd, 0) == DriveMap((), 1, True)


def test_unlisted_file_behind_an_empty_dhd_file_starts_at_zero() -> None:
    empty = LunFile(0, 0, Path("/x/d.dhd"), 0)
    layouts = build_disk_layouts((empty, lun(0, 1, 10)), None)
    assert [(layout.scsi_id, layout.lun, layout.start_block) for layout in layouts] == [(0, 0, 0), (0, 1, 0)]


@pytest.mark.parametrize(("start", "size", "tolerated"), [
    (10, 1, False),   # a partition starts in the gap block
    (9, 1, True),     # a partition ends right before it
    (11, 1, True),    # a partition starts right behind it
])
def test_gap_block_is_tolerated_only_without_a_partition_in_it(start: int, size: int, tolerated: bool) -> None:
    files = (LunFile(0, 0, Path("/x/d.dhd"), 10 * 512), lun(0, 1, 20))
    drive_map = (DriveMapEntry(0, 0, 0), DriveMapEntry(0, 1, 11))
    layouts = build_disk_layouts(files, drive_map, [partition(1, 1, start, size)])
    assert layouts[0].gap_tolerated is tolerated


def test_last_disk_grows_only_for_partitions_reaching_into_it() -> None:
    files = (DHD, lun(0, 1, 10))
    drive_map = (DriveMapEntry(0, 0, 0), DriveMapEntry(0, 1, 100))
    ends_before = build_disk_layouts(files, drive_map, [partition(1, 1, 50, 50)])
    assert ends_before[1].display_blocks == 10
    reaching = build_disk_layouts(files, drive_map, [partition(1, 1, 100, 30)])
    assert reaching[1].display_blocks == 30


def test_layout_shows_the_real_file_name() -> None:
    files = (DHD, LunFile(0, 1, Path("/x/Anders.s01"), 512))
    assert [layout.file_name for layout in build_disk_layouts(files, None)] == ["d.dhd", "Anders.s01"]


def test_texts_of_the_disk_notes() -> None:
    """The notes are shown to the user (tooltip, table, analysis log)."""
    no_end = build_disk_layouts((DHD,), DriveMap((DriveMapEntry(0, 0, 0),), None, False))[0].notes
    assert [(n.kind, n.short, n.detail, n.warning) for n in no_end] == [(
        NO_END_MARKER,
        "Laufwerkstabelle ohne Endmarke",
        "Die Laufwerkstabelle enthält keine Endmarke ($FF); das Ende des letzten Datenträgers ist daher unbekannt.",
        True,
    )]


@pytest.mark.parametrize(("next_start", "short"), [
    (101, "Datei fehlt"),
    (100, "Datei fehlt – Größe unbekannt"),
])
def test_missing_file_with_an_area_of_one_block_has_a_size(next_start: int, short: str) -> None:
    drive_map = (DriveMapEntry(0, 0, 0), DriveMapEntry(0, 1, 100), DriveMapEntry(0, 2, next_start))
    layouts = build_disk_layouts((DHD, lun(0, 2, 10)), drive_map)
    missing = layouts[1]
    assert missing.missing and missing.file_size_bytes == 0 and missing.file_blocks == 0
    assert missing.notes[0].short == short


def test_file_with_an_area_of_zero_blocks_is_shortened_by_all_its_blocks() -> None:
    files = (LunFile(0, 0, Path("/x/d.dhd"), 512), lun(0, 1, 10))
    layouts = build_disk_layouts(files, (DriveMapEntry(0, 0, 0), DriveMapEntry(0, 1, 0)))
    assert [(n.kind, n.short) for n in layouts[0].notes] == [(SHORTENED, "gekürzt eingetragen (1 Block ungenutzt)")]


def test_available_end_without_existing_files_is_zero() -> None:
    assert available_end_blocks(()) == 0
    missing_only = build_disk_layouts((DHD,), (DriveMapEntry(0, 1, 0),))
    assert available_end_blocks([layout for layout in missing_only if layout.missing]) == 0


TWO = build_disk_layouts((DHD, lun(0, 1, 50)), (DriveMapEntry(0, 0, 0), DriveMapEntry(0, 1, 100)))


def _parts(layouts, partitions):
    return {
        index: [(p.partition.partition_number, p.local_start, p.size_blocks, p.part_number, p.part_count,
                 p.disk_numbers) for p in parts]
        for index, parts in split_partitions(layouts, partitions).items()
    }


def test_partitions_of_size_0_and_1_at_the_disk_boundary() -> None:
    assert _parts(TWO, [partition(1, 1, 100, 0)]) == {0: [], 1: [(1, 0, 0, 1, 1, (1,))]}
    assert _parts(TWO, [partition(1, 1, 99, 0)]) == {0: [(1, 99, 0, 1, 1, (0,))], 1: []}
    assert _parts(TWO, [partition(1, 1, 0, 0)]) == {0: [(1, 0, 0, 1, 1, (0,))], 1: []}
    assert _parts(TWO, [partition(1, 1, 120, 0), partition(2, 2, 10, 5)]) == {
        0: [(2, 10, 5, 1, 1, (0,))], 1: [(1, 20, 0, 1, 1, (1,))]}
    assert _parts(TWO, [partition(1, 1, 100, 1)]) == {0: [], 1: [(1, 0, 1, 1, 1, (1,))]}
    assert _parts(TWO, [partition(1, 1, 90, 10)]) == {0: [(1, 90, 10, 1, 1, (0,))], 1: []}


def test_parts_are_numbered_by_block_not_by_id() -> None:
    # ID 0 / LUN 1 lies in front of the DHD file (ID 0 / LUN 0) in the block space.
    files = (LunFile(0, 0, Path("/x/d.dhd"), 60 * 512), lun(0, 1, 40))
    layouts = build_disk_layouts(files, (DriveMapEntry(0, 1, 0), DriveMapEntry(0, 0, 40)), [])
    assert [(layout.lun, layout.start_block) for layout in layouts] == [(0, 40), (1, 0)]
    assert _parts(layouts, [partition(1, 1, 30, 20)]) == {
        0: [(1, 0, 10, 2, 2, (1, 0))], 1: [(1, 30, 10, 1, 2, (1, 0))]}


def test_parts_are_ordered_by_their_start_not_their_size() -> None:
    files = (LunFile(0, 0, Path("/x/d.dhd"), 100 * 512), lun(0, 1, 100), lun(0, 2, 100))
    layouts = build_disk_layouts(files, (DriveMapEntry(0, 0, 0), DriveMapEntry(0, 2, 100), DriveMapEntry(0, 1, 105)))
    # A partition over 99..106: 1 block on the DHD file, 5 on ID 0/LUN 2, 1 on ID 0/LUN 1.
    parts = _parts(layouts, [partition(1, 1, 99, 7)])
    assert parts == {0: [(1, 99, 1, 1, 3, (0, 2, 1))], 1: [(1, 0, 1, 3, 3, (0, 2, 1))],
                     2: [(1, 0, 5, 2, 3, (0, 2, 1))]}


def test_remnant_of_one_block_has_a_range() -> None:
    assert deleted_ranges(TWO_DISKS, remnant(3, 20, 1)) == {0: (20, 21)}


def test_outside_drive_map_never_means_the_dhd_file() -> None:
    layouts = build_disk_layouts((DHD, lun(0, 1, 10)), None)
    assert [_outside_drive_map(layout) for layout in layouts] == [False, True]


@pytest.mark.parametrize(("start", "size", "reasons"), [
    (110, 0, ()),
    (110, 1, ((MISSING_DISK, 110),)),
    (120, 30, ((MISSING_DISK, 120),)),
])
def test_placements_on_a_missing_disk(start: int, size: int, reasons) -> None:
    drive_map = (DriveMapEntry(0, 0, 0), DriveMapEntry(0, 1, 100), DriveMapEntry(0, 2, 200))
    files = (DHD, lun(0, 2, 10))
    _layouts, _parts_, found = placements_for(files, drive_map, [partition(1, 1, start, size)])
    assert tuple((r.kind, r.block) for r in found.get(1, ())) == reasons


def test_segments_of_an_empty_and_a_one_block_disk() -> None:
    files = (LunFile(0, 0, Path("/x/d.dhd"), 0),)
    empty = build_disk_layouts(files, None, [partition(1, 0, 0, 0)])
    assert empty[0].display_blocks == 0
    assert build_disk_segments(empty[0], 0, split_partitions(empty, [partition(1, 0, 0, 0)])[0]) == ()
    one = build_disk_layouts((LunFile(0, 0, Path("/x/d.dhd"), 512),), None)
    assert describe(build_disk_segments(one[0], 0, ())) == [(FREE_KIND, 0, 1)]


def test_a_middle_disk_with_a_longer_file_is_clipped_at_its_area() -> None:
    files = (LunFile(0, 0, Path("/x/d.dhd"), 150 * 512), lun(0, 1, 10))
    layouts = build_disk_layouts(files, (DriveMapEntry(0, 0, 0), DriveMapEntry(0, 1, 100)))
    parts = split_partitions(layouts, [partition(1, 1, 90, 30)])
    segments = build_disk_segments(layouts[0], 0, parts[0])
    assert describe(segments) == [(FREE_KIND, 0, 90), (PARTITION_KIND, 90, 10), (UNUSED_KIND, 100, 50)]


def test_missing_disk_gap_behind_a_partition_starts_at_the_partition_end() -> None:
    drive_map = (DriveMapEntry(0, 0, 0), DriveMapEntry(0, 1, 100), DriveMapEntry(0, 2, 200))
    layouts = build_disk_layouts((DHD, lun(0, 2, 10)), drive_map)
    parts = split_partitions(layouts, [partition(1, 1, 120, 30)])
    assert describe(build_disk_segments(layouts[1], 1, parts[1])) == [
        (MISSING_KIND, 0, 20), (PARTITION_KIND, 20, 30), (MISSING_KIND, 50, 50)]


def test_find_lun_files_goes_on_behind_missing_luns(tmp_path: Path) -> None:
    dhd = build_dhd(tmp_path / "disk.dhd", 64)
    write_lun(dhd, 0, 2, 512)
    write_lun(dhd, 0, 5, 1024)
    files = find_lun_files(dhd)
    assert [(f.scsi_id, f.lun, f.size_bytes) for f in files] == [(0, 0, 64 * 512), (0, 2, 512), (0, 5, 1024)]


def test_segments_of_a_partition_across_two_disks_name_disk_and_parts() -> None:
    files = (DHD, lun(0, 1, 10))
    layouts = build_disk_layouts(files, (DriveMapEntry(0, 0, 0), DriveMapEntry(0, 1, 100)))
    parts = split_partitions(layouts, [partition(1, 1, 90, 20)])
    first = build_disk_segments(layouts[0], 0, parts[0])
    second = build_disk_segments(layouts[1], 1, parts[1])
    assert [(s.kind, s.disk_index, s.part_number, s.part_count, s.disk_numbers) for s in first] == [
        (FREE_KIND, 0, 1, 1, ()),
        (PARTITION_KIND, 0, 1, 2, (0, 1)),
    ]
    assert [(s.kind, s.disk_index, s.part_number, s.part_count, s.disk_numbers) for s in second] == [
        (PARTITION_KIND, 1, 2, 2, (0, 1)),
    ]
