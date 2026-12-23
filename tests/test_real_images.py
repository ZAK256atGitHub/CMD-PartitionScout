"""Evaluation of real images created with VICE and CMD HD DOS (Spec 021).

The expected values come from the emulated C64 (``LOAD"$=P",8``), not from
the parser of the application. Checks FR-029, FR-029a and FR-030 for every
checked-in scenario.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

import real_images
from tools.vice_testdata.evaluate import evaluate
from tools.vice_testdata.expected import app_type
from tools.vice_testdata.manifest import Manifest, verify_entry

NAMES = real_images.scenario_names()


def test_real_images_are_checked_in() -> None:
    assert NAMES, "keine echten Abbilder in test_data/real/ eingecheckt"


def test_manifest_and_files_match() -> None:
    files = {path.name for path in real_images.REAL_DIR.iterdir()}
    expected_files = {"manifest.json"}
    for name in NAMES:
        expected_files |= {f"{name}.dhd.xz", f"{name}.expected.json", *real_images.lun_images(name)}
    assert files == expected_files


MAX_SCENARIO_BYTES = 1 << 20
MAX_LUN_SET_BYTES = 2 << 20


def scenario_files(name: str) -> list[Path]:
    """Checked-in files of a scenario: DHD image, LUN files and expected values."""
    names = [f"{name}.dhd.xz", *real_images.lun_images(name), f"{name}.expected.json"]
    return [real_images.REAL_DIR / file_name for file_name in names]


@pytest.mark.parametrize("name", NAMES)
def test_checked_in_files_of_a_scenario_stay_small(name: str) -> None:
    """Size of the test data per scenario (021 SC-005, 023 SC-005, 024 SC-005, 026 SC-004, 027 SC-005).

    At most 1 MiB per scenario, at most 2 MiB for sets with LUN files;
    every single file at most 1 MiB (023 SC-005). That no file lies outside a
    scenario is checked by ``test_manifest_and_files_match``.
    """
    limit = MAX_LUN_SET_BYTES if real_images.lun_images(name) else MAX_SCENARIO_BYTES
    sizes = {path.name: path.stat().st_size for path in scenario_files(name)}
    assert sum(sizes.values()) <= limit, f"{name}: {sum(sizes.values())} Bytes > {limit} ({sizes})"
    too_large = {file_name: size for file_name, size in sizes.items() if size > MAX_SCENARIO_BYTES}
    assert not too_large, f"{name}: Dateien über {MAX_SCENARIO_BYTES} Bytes: {too_large}"


@pytest.mark.parametrize("name", NAMES)
def test_partitions_match_the_c64(real_image, name: str) -> None:
    """FR-029: count, order, number, name and type as from the C64."""
    image = real_image(name)
    result = evaluate(image.path)
    c64 = image.expected["c64"]["partitions"]
    assert [(p[0], p[1], p[2]) for p in result.partitions] == [
        (p["number"], p["name"], app_type(p["type_text"])) for p in c64
    ]


@pytest.mark.parametrize("name", NAMES)
def test_further_signatures_only_from_installations(real_image, name: str) -> None:
    """Spec 026 (T013, SC-003): only scenarios with several installations have further signatures.

    So for all others, evaluation and scrub ranges stay as before.
    """
    image = real_image(name)
    result = evaluate(image.path)
    installs = image.expected["scenario_values"].get("installs", [])
    expected = tuple(item["start_block"] for item in installs[1:])
    assert result.further_x_blocks == expected
    notes = [short for disk in result.disks for short in disk[5] if short == "weitere Signatur"]
    assert len(notes) == len(expected)


def _match_hints(hints: tuple[str, ...], expected: list[str]) -> tuple[list[str], list[str]]:
    """One-to-one match via partial texts; returns the remaining entries and texts."""
    remaining = list(hints)
    unmatched = []
    for text in expected:
        found = next((hint for hint in remaining if text in hint), None)
        if found is None:
            unmatched.append(text)
        else:
            remaining.remove(found)
    return remaining, unmatched


@pytest.mark.parametrize("name", NAMES)
def test_structures_are_recognised_and_log_is_clean(real_image, name: str) -> None:
    """FR-029a: signature, configuration block, drive map; log without errors, hints as expected."""
    image = real_image(name)
    result = evaluate(image.path)
    assert result.x_blocks is not None
    assert result.config_fields
    assert any(status == "end_marker" for _slot, _raw, status, _start in result.slots)
    assert result.error_texts() == ()
    remaining, unmatched = _match_hints(result.hint_texts(), image.expected["scenario_values"]["expected_hints"])
    assert (remaining, unmatched) == ([], []), (
        f"übrige Hinweise im Log: {remaining}; nicht gefundene erwartete Hinweise: {unmatched}"
    )


@pytest.mark.parametrize("name", NAMES)
def test_checked_in_image_contains_no_hd_dos(name: str) -> None:
    """FR-030: checksum matches, zeroed ranges contain only zero bytes."""
    manifest = Manifest.load(real_images.MANIFEST)
    data = verify_entry(real_images.REAL_DIR, manifest.scenarios[name])
    assert manifest.scenarios[name].zero_ranges
    assert len(data) == manifest.scenarios[name].size_bytes


def test_hint_matching_is_one_to_one() -> None:
    assert _match_hints(("a reicht x", "b reicht y"), ["reicht", "reicht"]) == ([], [])
    assert _match_hints(("a reicht x",), ["reicht", "reicht"]) == ([], ["reicht"])
    assert _match_hints(("a reicht x", "anders"), ["reicht"]) == (["anders"], [])


def test_unpack_checks_the_hash(tmp_path: Path, monkeypatch) -> None:
    name = NAMES[0]
    entry = dict(real_images.manifest_entry(name), sha256_scrubbed="0" * 64)
    monkeypatch.setattr(real_images, "manifest_entry", lambda _name: entry)
    with pytest.raises(AssertionError, match="SHA-256"):
        real_images.unpack(name, tmp_path)


# --- deleted partitions (Spec 022) ------------------------------------------

from cmd_partitionscout.dhd_analysis import BLOCK_SIZE  # noqa: E402
from cmd_partitionscout.partition_table import (  # noqa: E402
    CMD_SECTOR_SIZE,
    PARTITION_ENTRY_SIZE,
    PARTITION_TABLE_ENTRY_COUNT,
    decode_petascii,
    overlapping_pairs,
    read_partition_table,
)

WITH_DELETED = [name for name in NAMES if "deleted" in real_images.expected(name)["scenario_values"]]


def test_an_image_with_deleted_partitions_is_checked_in() -> None:
    assert WITH_DELETED, "kein eingechecktes Szenario mit gelöschten Partitionen (Spec 022)"


def _table(path: Path):
    result = evaluate(path)
    table = read_partition_table(path, result.x_blocks * BLOCK_SIZE)
    assert table.status == "success"
    return result, table


def _raw_entries(table) -> dict[int, bytes]:
    """Raw bytes of all entries of the table, by partition number."""
    entries = {}
    for sector in table.sectors:
        index = (sector.byte_offset - table.location.table_byte_offset) // CMD_SECTOR_SIZE
        for slot in range(PARTITION_TABLE_ENTRY_COUNT):
            entries[index * PARTITION_TABLE_ENTRY_COUNT + slot] = sector.raw_data[
                slot * PARTITION_ENTRY_SIZE:(slot + 1) * PARTITION_ENTRY_SIZE]
    return entries


@pytest.mark.parametrize("name", WITH_DELETED)
def test_deleted_entries_remain_as_empty_entries_with_their_name(real_image, name: str) -> None:
    """FR-011, US2 scenario 2: type 00, name kept, not in the partition list."""
    image = real_image(name)
    result, table = _table(image.path)
    raw = _raw_entries(table)
    shown = {p[0] for p in result.partitions}
    for deleted in image.expected["scenario_values"]["deleted"]:
        entry = raw[deleted["number"]]
        assert entry[2] == 0x00, f"Eintrag {deleted['number']} hat Typ ${entry[2]:02X}"
        assert decode_petascii(entry[5:21]) == deleted["name"]
        assert deleted["number"] not in shown


@pytest.mark.parametrize("name", WITH_DELETED)
def test_occupied_partitions_are_contiguous_without_overlap(real_image, name: str) -> None:
    """FR-011, US2 scenarios 1 and 3: HD-Tools has moved up, no gap, no overlap."""
    image = real_image(name)
    result, table = _table(image.path)
    assert [(p[0], p[1]) for p in result.partitions] == [
        (p["number"], p["name"]) for p in image.expected["c64"]["partitions"]
    ]
    assert overlapping_pairs(table.partitions) == ()
    system = next(p for p in table.partitions if p.is_system_partition)
    end = system.start_scsi_blocks + system.size_scsi_blocks
    for partition in sorted((p for p in table.partitions if not p.is_system_partition),
                            key=lambda p: p.start_scsi_blocks):
        assert partition.start_scsi_blocks == end, f"Lücke oder Überlappung vor Partition {partition.partition_number}"
        end = partition.start_scsi_blocks + partition.size_scsi_blocks


@pytest.mark.parametrize("name", WITH_DELETED)
def test_log_lists_deleted_entries_separately(real_image, name: str) -> None:
    """Spec 029 (T014, research R8): remnants are listed one by one in the log, not with the empty entries.

    Per sector, empty entries + remnants + used entries make 8.
    """
    image = real_image(name)
    result, table = _table(image.path)
    occupied = {p["number"] for p in image.expected["c64"]["partitions"]}
    deleted = {d["number"] for d in image.expected["scenario_values"]["deleted"]}
    assert deleted == {d.partition_number for d in table.deleted}
    texts = [text for _severity, text, _values in result.log_entries]
    for sector in table.sectors:
        index = (sector.byte_offset - table.location.table_byte_offset) // CMD_SECTOR_SIZE
        numbers = range(index * PARTITION_TABLE_ENTRY_COUNT, (index + 1) * PARTITION_TABLE_ENTRY_COUNT)
        empty = sum(1 for n in numbers if n not in occupied and n not in deleted)
        suffix = f"in Sektor {index} übersprungen."
        lines = [text for text in texts if text.endswith(suffix) and "leer" in text]
        if empty == 0:
            assert lines == []
        else:
            noun = "leerer Eintrag" if empty == 1 else "leere Einträge"
            assert lines == [f"{empty} {noun} {suffix}"]
    remnant_lines = [text for text in texts if text.startswith("Eintrag ") and "Rest einer" in text]
    assert len(remnant_lines) == len(deleted)
    for number in deleted:
        assert sum(text.startswith(f"Eintrag {number} ") for text in remnant_lines) == 1
    assert not any("überschneiden sich" in text for text in texts)
    assert result.error_texts() == ()


def test_geloescht_keeps_a_remnant_inside_a_moved_partition(real_image) -> None:
    """SC-005: at least two remnants, one with an old start inside a used partition."""
    image = real_image("geloescht")
    _result, table = _table(image.path)
    raw = _raw_entries(table)
    starts = [int.from_bytes(raw[d["number"]][21:24], "big") for d in image.expected["scenario_values"]["deleted"]]
    assert len(starts) >= 2
    inside = [start for start in starts for p in table.partitions
              if not p.is_system_partition and p.start_scsi_blocks <= start < p.start_scsi_blocks + p.size_scsi_blocks]
    assert inside, f"kein Rest-Start {starts} liegt in einer belegten Partition"


# --- Spec 023: start offset, disk size, remnants in following sectors ---------------

from cmd_partitionscout.disk_set import (  # noqa: E402
    available_end_blocks,
    build_disk_layouts,
    find_lun_files,
    read_drive_map,
)

DEFAULT_START_BLOCK = 384


def _start_block(name: str) -> int:
    values = real_images.expected(name)["scenario_values"]
    if "installs" in values:
        return values["installs"][0]["start_block"]  # Spec 026: HD-DOS boots the lower system
    return values.get("start_block", DEFAULT_START_BLOCK)


WITH_START_BLOCK = [name for name in NAMES if "start_block" in real_images.expected(name)["scenario_values"]]


@pytest.mark.parametrize("name", NAMES)
def test_signature_lies_at_the_start_block(real_image, name: str) -> None:
    """FR-010: the application finds the signature exactly at the start block from create sys."""
    assert evaluate(real_image(name).path).x_blocks == _start_block(name)


def test_images_with_other_start_blocks_are_checked_in() -> None:
    """SC-003: start block 0 and a start block above the default 384."""
    starts = {_start_block(name) for name in WITH_START_BLOCK}
    assert 0 in starts, "kein eingechecktes Szenario mit Startblock 0"
    assert any(start > DEFAULT_START_BLOCK for start in starts), "kein Szenario mit Startblock über 384"


@pytest.mark.parametrize("name", WITH_START_BLOCK)
def test_log_names_the_start_block_and_the_drive_booted(real_image, name: str) -> None:
    """FR-007, FR-010, FR-016: log names X; the drive booted with HD-DOS after the installation."""
    image = real_image(name)
    start = _start_block(name)
    texts = [text for _severity, text, _values in evaluate(image.path).log_entries]
    assert f"Stelle X = {start}: Signatur gefunden. Die CMD-HD beginnt bei Block {start}." in texts
    assert image.expected["c64"]["drive_status"].startswith("73, CMD HD DOS")


# Only for hinter_dateiende does VICE report a larger disk than the file (disk_size); the
# manifest does not list disk_size, and the tests do not load the scenario files (Python 3.10).
# Sets with several drives are checked by the tests for Spec 024.
WITHOUT_DISK_SIZE = [name for name in NAMES
                     if name != "hinter_dateiende" and not real_images.lun_images(name)]


@pytest.mark.parametrize("name", WITHOUT_DISK_SIZE)
def test_disk_ends_at_the_file_size_without_overlap(real_image, name: str) -> None:
    """FR-004: drive map and available end match the disk size, no overlap."""
    image = real_image(name)
    base = _start_block(name) * BLOCK_SIZE
    drive_map = read_drive_map(image.path, base)
    files = find_lun_files(image.path)
    layouts = build_disk_layouts(files, drive_map)
    assert len(layouts) == 1
    end = available_end_blocks(layouts)
    assert end == image.manifest["size_bytes"] // BLOCK_SIZE
    result = read_partition_table(image.path, base, available_end_bytes=end * BLOCK_SIZE)
    assert result.status == "success"
    assert not any(p.extends_beyond_file_end for p in result.partitions)
    assert overlapping_pairs(result.partitions) == ()


SIZES = {name: real_images.manifest_entry(name)["size_bytes"] for name in NAMES}


def test_small_and_large_disks_are_checked_in(real_image) -> None:
    """SC-003, FR-003: disk ≤ 2 MiB and ≥ 256 MiB; on the large one a partition starts behind 32 MiB."""
    assert any(size <= 2 * 1024 * 1024 for size in SIZES.values()), "keine Platte mit höchstens 2 MiB"
    large = [name for name, size in SIZES.items() if size >= 256 * 1024 * 1024]
    assert large, "keine Platte mit mindestens 256 MiB"
    image = real_image(large[0])
    starts = [start for _number, _name, _type, start, _size, _beyond in evaluate(image.path).partitions]
    assert any(start >= 65536 for start in starts), f"keine Partition beginnt hinter 32 MiB: {starts}"


def test_remnants_in_two_following_sectors_are_checked_in() -> None:
    """FR-011, SC-006: remnants in at least two following sectors, one without and one with used entries."""
    for name in WITH_DELETED:
        expected = real_images.expected(name)
        deleted_sectors = {d["number"] // PARTITION_TABLE_ENTRY_COUNT for d in expected["scenario_values"]["deleted"]}
        occupied_sectors = {p["number"] // PARTITION_TABLE_ENTRY_COUNT for p in expected["c64"]["partitions"]}
        following = deleted_sectors - {0}
        if len(following) >= 2 and following - occupied_sectors and following & occupied_sectors:
            return
    pytest.fail("kein Szenario mit Resten in zwei Folgesektoren (einer davon ohne belegte Einträge)")


def _small_files_have_holes(path: Path) -> bool:
    """Whether the space of a small file can be checked.

    macOS decides by itself: the same 2 MiB copy had holes on an Intel runner and
    none on Apple silicon (Spec 042). Only large images need them, and those are
    checked on macOS as well.
    """
    return hasattr(path.stat(), "st_blocks") and sys.platform != "darwin"


def test_unpack_writes_large_images_sparse(tmp_path: Path) -> None:
    """Spec 023 research R7: unpacked images take hardly any space in tmp_path, content unchanged."""
    import hashlib

    name = max(NAMES, key=lambda n: real_images.manifest_entry(n)["size_bytes"])
    entry = real_images.manifest_entry(name)
    path = real_images.unpack(name, tmp_path)
    assert path.stat().st_size == entry["size_bytes"]
    assert hashlib.sha256(path.read_bytes()).hexdigest() == entry["sha256_scrubbed"]
    if hasattr(path.stat(), "st_blocks"):
        assert path.stat().st_blocks * 512 < entry["size_bytes"] // 4


# --- Spec 024: sets of several files --------------------------------------

def _mini_set(tmp_path: Path, monkeypatch, lun_hash: str | None = None) -> tuple[Path, bytes, dict]:
    """Small artificial set with its own manifest: DHD file and two LUN files."""
    import hashlib
    import json
    import lzma

    real = tmp_path / "real"
    real.mkdir()
    dhd = b"\x01" * 512 + bytes(300 * 1024) + b"\x02" * 512
    luns = {"mini.s10.xz": bytes(200 * 1024), "mini.s01.xz": bytes(100 * 1024)}
    (real / "mini.dhd.xz").write_bytes(lzma.compress(dhd, format=lzma.FORMAT_XZ))
    lun_files = []
    for image, data in luns.items():
        (real / image).write_bytes(lzma.compress(data, format=lzma.FORMAT_XZ))
        lun_files.append({"image": image, "size_bytes": len(data), "sha256_raw": "0" * 64,
                          "sha256_scrubbed": lun_hash or hashlib.sha256(data).hexdigest()})
    entry = {"image": "mini.dhd.xz", "size_bytes": len(dhd), "sha256_scrubbed": hashlib.sha256(dhd).hexdigest(),
             "lun_files": lun_files}
    manifest = real / "manifest.json"
    manifest.write_text(json.dumps({"format": 1, "scenarios": {"mini": entry}}), encoding="utf-8")
    monkeypatch.setattr(real_images, "REAL_DIR", real)
    monkeypatch.setattr(real_images, "MANIFEST", manifest)
    return real, dhd, luns


def test_unpack_writes_dhd_and_lun_files_side_by_side(tmp_path: Path, monkeypatch) -> None:
    _real, dhd, luns = _mini_set(tmp_path, monkeypatch)
    target = tmp_path / "out"
    target.mkdir()
    path = real_images.unpack("mini", target, chunk_size=64 * 1024)
    assert path == target / "mini.dhd"
    assert path.read_bytes() == dhd
    assert sorted(p.name for p in target.iterdir()) == ["mini.dhd", "mini.s01", "mini.s10"]
    for image, data in luns.items():
        unpacked = target / image[:-3]
        assert unpacked.read_bytes() == data
        if _small_files_have_holes(unpacked):
            assert unpacked.stat().st_blocks * 512 < len(data) // 4


def test_unpack_checks_the_hash_of_every_lun_file(tmp_path: Path, monkeypatch) -> None:
    _mini_set(tmp_path, monkeypatch, lun_hash="0" * 64)
    with pytest.raises(AssertionError, match="mini.s10.xz: SHA-256"):
        real_images.unpack("mini", tmp_path)


# --- Spec 024: real sets with several drives -------------------------------

from cmd_partitionscout.partition_table import PartitionEntry  # noqa: E402,F401
from cmd_partitionscout.disk_set_analysis import analyse_disk_set  # noqa: E402

WITH_DRIVES = [name for name in NAMES if "drives" in real_images.expected(name)["c64"]]
NOT_IN_MAP = "nicht in Laufwerkstabelle"


def test_images_with_several_drives_are_checked_in() -> None:
    assert WITH_DRIVES, "kein eingechecktes Szenario mit mehreren Laufwerken (Spec 024)"


def _expected_starts(name: str) -> dict[tuple[int, int], int]:
    return {key: start for key, start in real_images.expected_drive_starts(name).items() if key is not None}


def _layouts_and_parts(path: Path):
    # Same evaluation as the app (analyse_disk_set), without a lock.
    analysis = analyse_disk_set(path, find_lun_files(path))
    return evaluate(path), analysis.layouts, analysis.parts_by_disk


@pytest.mark.parametrize("name", WITH_DRIVES)
def test_drives_lie_in_table_order(real_image, name: str) -> None:
    """FR-013: drives as c64.drives, start blocks by table order, only expected hints."""
    image = real_image(name)
    expected = image.expected
    # Outside the table: in_table = false or removed again (Spec 027, [[remove_drive]]).
    outside = ({(d["id"], d["lun"]) for d in expected["scenario_values"]["drives"]}
               - {tuple(d) for d in expected["c64"]["drives"]})
    result = evaluate(image.path)
    shown = {(scsi_id, lun): (start, notes) for _file, scsi_id, lun, start, _blocks, notes in result.disks}
    assert set(shown) == {tuple(d) for d in expected["c64"]["drives"]} | outside
    starts = _expected_starts(name)
    for key, (start, notes) in shown.items():
        assert start == starts[key], f"ID {key[0]}/LUN {key[1]} beginnt bei {start} statt {starts[key]}"
        assert notes == ((NOT_IN_MAP,) if key in outside else ()), f"ID {key[0]}/LUN {key[1]}: {notes}"


@pytest.mark.parametrize("name", WITH_DRIVES)
def test_every_drive_hint_is_in_the_log(real_image, name: str) -> None:
    """FR-016: every hint of a drive is also in the analysis log (like tests/test_analysis_log.py)."""
    result, layouts, _parts = _layouts_and_parts(real_image(name).path)
    texts = {text: severity for severity, text, _values in result.log_entries}
    for index, layout in enumerate(layouts):
        for note in layout.notes:
            assert f"Datenträger {index}: {note.detail}" in texts, f"Hinweis {note.short!r} fehlt im Log"


def _crossing(layouts, parts_by_disk):
    """Partitions that reach across a drive boundary: number -> drives of the parts."""
    crossing = {}
    for parts in parts_by_disk.values():
        for part in parts:
            if part.part_count > 1:
                crossing[part.partition.partition_number] = (part.partition.partition_name, part.disk_numbers)
    return crossing


def test_a_partition_crosses_a_drive_boundary(real_image) -> None:
    """FR-013, FR-016, SC-003: split into two parts on two drives, named in the log."""
    found = []
    for name in WITH_DRIVES:
        image = real_image(name)
        result, layouts, parts = _layouts_and_parts(image.path)
        texts = [text for _severity, text, _values in result.log_entries]
        for number, (partition_name, disks) in _crossing(layouts, parts).items():
            if len(disks) == 2 and disks[0] != disks[1]:
                assert f"Partition {number} „{partition_name}“ verteilt sich auf 2 Datenträger " \
                       f"({disks[0]}, {disks[1]})." in texts
                found.append((name, number))
        assert result.error_texts() == ()
        remaining, unmatched = _match_hints(result.hint_texts(), image.expected["scenario_values"]["expected_hints"])
        assert (remaining, unmatched) == ([], [])
    assert found, "keine Partition über eine Laufwerksgrenze"


def test_luns_grenze_splits_two_partitions_at_both_boundaries(real_image) -> None:
    """research.md addendum R4: GRENZE across 8192 (DHD → .s10), ZWEITE across 14336 (.s10 → .s01)."""
    _result, layouts, parts = _layouts_and_parts(real_image("luns_grenze").path)
    names = {index: layout.file_name for index, layout in enumerate(layouts)}
    crossing = {number: (partition_name, tuple(names[d] for d in disks))
                for number, (partition_name, disks) in _crossing(layouts, parts).items()}
    assert crossing == {
        1: ("GRENZE", ("luns_grenze.dhd", "luns_grenze.s10")),
        3: ("ZWEITE", ("luns_grenze.s10", "luns_grenze.s01")),
    }


def test_missing_lun_file_is_shown_as_missing(real_image, tmp_path: Path) -> None:
    """spec.md edge cases: if a LUN file is missing, the application shows the drive with a hint."""
    import shutil

    image = real_image("luns_grenze")
    for path in image.path.parent.iterdir():
        if path.suffix != ".s10":
            shutil.copyfile(path, tmp_path / path.name)
    result = evaluate(tmp_path / image.path.name)
    shown = {(scsi_id, lun): (file_name, notes) for file_name, scsi_id, lun, _start, _blocks, notes in result.disks}
    assert shown[(1, 0)] == ("luns_grenze.s10", ("Datei fehlt",))
    assert shown[(0, 1)][1] == () and shown[(0, 0)][1] == ()
    assert "Datenträger 2: Die Laufwerkstabelle nennt ID 1 / LUN 0, aber die Datei luns_grenze.s10 fehlt." \
        in result.error_texts()


# Bytes from $5E0 on are only set by HD-DOS (create sys v1.12, lines 1470–1540): 32-byte header
# with the identifier „cmd hd“ and machine code. The fixture only rebuilds the
# table pointer at $5E6/$5E7 (to its own partition table at sector 8)
# and the signature at $5F0.
HD_DOS_ONLY = range(0x5E0, 0x5F0)


def test_lun_fixture_writes_the_same_drive_table_as_hd_dos(real_image, tmp_path: Path) -> None:
    """FR-015, research R9: tests/lun_fixtures.build_dhd against the real set luns_grenze."""
    from lun_fixtures import build_dhd

    image = real_image("luns_grenze")
    starts = _expected_starts("luns_grenze")
    order = [tuple(d) for d in image.expected["c64"]["drives"]]
    end = max(starts.values()) + 2 * 1024 * 1024 // BLOCK_SIZE
    fixture = build_dhd(tmp_path / "fixture.dhd", blocks=1024,
                        drive_map=[(scsi_id, lun, starts[(scsi_id, lun)]) for scsi_id, lun in order],
                        table_end=end)
    base = _start_block("luns_grenze") * BLOCK_SIZE
    real = image.path.read_bytes()[base + 0x500:base + 0x600]
    synthetic = fixture.read_bytes()[0x500:0x600]
    differing = [0x500 + i for i in range(0x100) if real[i] != synthetic[i]]
    assert [offset for offset in differing if offset not in HD_DOS_ONLY] == []
    # Drive map 4 × 56 bytes and signature equal, same evaluation of the table
    assert real[:0xE0] == synthetic[:0xE0]
    assert real[0xF0:] == synthetic[0xF0:]
    assert read_drive_map(image.path, base) == read_drive_map(fixture, 0)


def test_luns_loeschen_moves_partitions_from_another_drive(real_image) -> None:
    """FR-012, FR-013, US3: deleting before partitions on .s10; they move up into the DHD file.

    research.md addendum R8: afterwards D81 and D41 lie from 528 on, the remnant
    of GRENZE keeps the old start 528, NEU reaches across 8192 again.
    """
    image = real_image("luns_loeschen")
    result, layouts, parts = _layouts_and_parts(image.path)
    assert [(p[0], p[1], p[2]) for p in result.partitions] == [
        (p["number"], p["name"], app_type(p["type_text"])) for p in image.expected["c64"]["partitions"]
    ]
    assert [(p[1], p[3], p[4]) for p in result.partitions[1:]] == [
        ("D81", 528, 1600), ("D41", 2128, 342), ("NEU", 2470, 8192)]
    assert image.expected["scenario_values"]["deleted"] == [{"number": 1, "name": "GRENZE"}]
    assert result.error_texts() == ()
    remaining, unmatched = _match_hints(result.hint_texts(), image.expected["scenario_values"]["expected_hints"])
    assert (remaining, unmatched) == ([], [])
    names = {index: layout.file_name for index, layout in enumerate(layouts)}
    crossing = {number: (partition_name, tuple(names[d] for d in disks))
                for number, (partition_name, disks) in _crossing(layouts, parts).items()}
    assert crossing == {4: ("NEU", ("luns_loeschen.dhd", "luns_loeschen.s10"))}


def test_luns_loeschfehler_keeps_the_table_from_before_the_delete(real_image) -> None:
    """US3, research.md addendum R8: deleting across drive boundaries aborts, table unchanged.

    The application sees a consistent table with KLEIN; no errors, no
    remnants. It does not read the damaged data.
    """
    image = real_image("luns_loeschfehler")
    values = image.expected["scenario_values"]
    assert values["delete_fails"] is True and values["deleted"] == []
    assert [s["action"] for s in values["steps"]][-1] == "delete"
    result, table = _table(image.path)
    assert [(p[0], p[1], p[3], p[4]) for p in result.partitions[1:]] == [
        (1, "KLEIN", 528, 128), (2, "GRENZE", 656, 8192), (3, "D81", 8848, 1600), (4, "ZWEITE", 10448, 4096),
        (5, "D41", 14544, 342)]
    assert [p["number"] for p in image.expected["c64"]["partitions"]] == [0, 1, 2, 3, 4, 5]
    assert overlapping_pairs(table.partitions) == ()
    assert result.error_texts() == ()


def test_an_image_with_55_drives_in_mixed_order_is_checked_in() -> None:
    """FR-011, SC-003: 55 drives in the table, not in ID/LUN order, one LUN file outside."""
    for name in WITH_DRIVES:
        expected = real_images.expected(name)
        table = [tuple(d) for d in expected["c64"]["drives"]]
        outside = [d for d in expected["scenario_values"]["drives"] if not d["in_table"]]
        if len(table) == 55 and table != sorted(table) and outside:
            return
    pytest.fail("kein Szenario mit 55 Laufwerken in gemischter Reihenfolge und einer LUN-Datei außerhalb der Tabelle")


def test_shared_set_can_be_opened_and_closed_twice(real_image) -> None:
    """T014: the session-wide set viele_luns is locked when opened and free again when closed."""
    from cmd_partitionscout.project_file import LockResult, ProjectFileManager

    path = real_image("viele_luns").path
    for _ in range(2):
        manager = ProjectFileManager()
        assert manager.open(path) == LockResult.SUCCESS
        assert len(manager.current_files) == 56
        manager.close()


# --- Spec 026: old system below a new system and start block 32640 --------------

from tools.vice_testdata.expected import NO_RESPONSE  # noqa: E402
from log_coverage import assert_view_hints_in_log  # noqa: E402
from test_analysis_log import analyse  # noqa: E402

FURTHER = "Stelle X = 4096: weitere Signatur. HD-DOS benutzt sie nicht, es nimmt die erste ab X = 0."


def _require(name: str) -> None:
    if name not in NAMES:
        pytest.fail(f"Szenario {name} ist nicht eingecheckt (Spec 026)")


def test_altes_system_shows_the_lower_system(real_image) -> None:
    """FR-007, FR-009, SC-002: HD-DOS and the application show the lower system, the upper one is a hint."""
    _require("altes_system")
    image = real_image("altes_system")
    result = evaluate(image.path)
    assert result.x_blocks == 384
    assert result.further_x_blocks == (4096,)
    assert [(p[0], p[1]) for p in result.partitions] == [(0, "SYSTEM"), (1, "ALT")]
    assert [(p["number"], p["name"]) for p in image.expected["c64"]["partitions"]] == [(0, "SYSTEM"), (1, "ALT")]
    assert image.expected["c64"]["drive_status"].startswith("73, CMD HD DOS")
    texts = [text for _severity, text, _values in result.log_entries]
    assert FURTHER in texts
    assert "weitere Signatur" in result.disks[0][5]
    log, sources = analyse(image.path)
    assert_view_hints_in_log(log, sources)


def test_neuinstallation_abgebrochen_shows_the_old_system_without_partitions(real_image) -> None:
    """FR-007a, research R3, D7: HD-DOS does not respond; the application shows the old system without partitions."""
    _require("neuinstallation_abgebrochen")
    image = real_image("neuinstallation_abgebrochen")
    result = evaluate(image.path)
    assert result.x_blocks == 384
    assert result.further_x_blocks == (4096,)
    assert result.partitions == ()
    assert image.expected["c64"]["drive_status"] == NO_RESPONSE
    assert image.expected["c64"]["partitions"] == []
    assert image.expected["scenario_values"]["installs"][1] == {
        "start_block": 4096, "clear_below": False, "expect_error": "WRITE ERROR 4"}
    hints = result.hint_texts()
    assert FURTHER in hints
    assert any("Systempartition verworfen" in text for text in hints)
    log, sources = analyse(image.path)
    assert_view_hints_in_log(log, sources)


def test_start_max_has_the_signature_at_the_upper_limit(real_image) -> None:
    """FR-008: start block 32640, partitions as $=P, no further signature."""
    _require("start_max")
    image = real_image("start_max")
    result = evaluate(image.path)
    assert result.x_blocks == 32640
    assert result.further_x_blocks == ()
    assert [(p[0], p[1]) for p in result.partitions] == [(0, "SYSTEM"), (1, "OBEN"), (2, "D41")]
    assert result.error_texts() == () and result.hint_texts() == ()


# --- Spec 027: drive removed with „add drive“ -----------------------------------

REMOVED_HINT = ("Datenträger 2: ID 1 / LUN 0 steht nicht in der Laufwerkstabelle der DHD-Datei; "
                "der Datenträger wurde lückenlos hinter den übrigen angeordnet.")


def test_luns_entfernt_shows_the_removed_drive_behind_the_others(real_image) -> None:
    """FR-013, SC-004, research R3: .s10 still lies next to it but is no longer in the table."""
    _require("luns_entfernt")
    image = real_image("luns_entfernt")
    expected = image.expected
    assert expected["c64"]["drives"] == [[0, 0], [0, 1]]
    assert expected["scenario_values"]["removed_drives"] == [{"id": 1, "lun": 0}]
    result = evaluate(image.path)
    assert [(d[0], d[1], d[2], d[3], d[4], d[5]) for d in result.disks] == [
        ("luns_entfernt.dhd", 0, 0, 0, 8192, ()),
        ("luns_entfernt.s01", 0, 1, 8192, 4096, ()),
        ("luns_entfernt.s10", 1, 0, 12288, 6144, (NOT_IN_MAP,)),
    ]
    assert [(p[0], p[1]) for p in result.partitions] == [
        (p["number"], p["name"]) for p in expected["c64"]["partitions"]]
    assert not any(p[5] for p in result.partitions)  # none reaches beyond the end of the files
    # Spec 028 US3: ZWEITE and D41 lie (partly) on .s10, outside the drive map.
    unreachable = "auf luns_entfernt.s10, der nicht in der Laufwerkstabelle steht; HD-DOS erreicht diesen Teil nicht."
    assert result.hint_texts() == (
        f"Partition 3 „ZWEITE“, Typ Native, Start bei Block 10320, 4096 Blöcke (2 MB) – übernommen. "
        f"Sie liegt ab Block 12288 {unreachable}",
        f"Partition 4 „D41“, Typ 1541, Start bei Block 14416, 342 Blöcke (171 KB) – übernommen. "
        f"Sie liegt ab Block 14416 {unreachable}",
        REMOVED_HINT,
    )
    assert result.error_texts() == ()
    # The partition table is the same as before the removal (luns_grenze).
    assert result.partitions == evaluate(real_image("luns_grenze").path).partitions


def test_luns_entfernt_without_the_removed_file(real_set_copy) -> None:
    """FR-004, research R3: without .s10, ZWEITE and D41 reach beyond the end of the existing files.

    Spec 028: the end of the drive map is known (block 12288), the hint names it.
    """
    _require("luns_entfernt")
    path = real_set_copy("luns_entfernt")
    (path.parent / "luns_entfernt.s10").unlink()
    result = evaluate(path)
    assert [(d[0], d[1], d[2], d[3]) for d in result.disks] == [
        ("luns_entfernt.dhd", 0, 0, 0), ("luns_entfernt.s01", 0, 1, 8192)]
    assert [p[0] for p in result.partitions if p[5]] == [3, 4]
    assert len(result.hint_texts()) == 2
    assert [text.split("übernommen. ")[1] for text in result.hint_texts()] == [
        f"Sie reicht über das Ende der Laufwerkstabelle hinaus (ab Block {block}); HD-DOS erreicht diesen Teil nicht."
        for block in (12288, 14416)]
    assert result.error_texts() == ()
    log, sources = analyse(path)
    assert_view_hints_in_log(log, sources)


# --- Spec 029: remnants of deleted partitions in the application ------------------

# research R1: all remnants of the checked-in images (number, name, start, size)
REMNANTS = {
    "geloescht": [(3, "DRITTE", 870, 1600), (5, "LETZTE", 3153, 342)],
    "folgesektoren": [(10, "ZEHN", 1212, 128), (17, "SIEBZEHN", 1212, 342),
                      (18, "ACHTZEHN", 1212, 128), (20, "ZWANZIG", 1212, 1600)],
    "luns_loeschen": [(1, "GRENZE", 528, 8192)],
}


@pytest.mark.parametrize("name", NAMES)
def test_remnants_of_every_real_image(real_image, name: str) -> None:
    """T004, SC-001: exactly the remnants from research R1, partitions without overlap."""
    image = real_image(name)
    _result, table = _table(image.path)
    found = [(d.partition_number, d.partition_name, d.start_scsi_blocks, d.size_scsi_blocks)
             for d in table.deleted]
    assert found == REMNANTS.get(name, [])
    assert overlapping_pairs(table.partitions) == ()
    assert not {d.partition_number for d in table.deleted} & {p.partition_number for p in table.partitions}


@pytest.mark.parametrize("name", WITH_DELETED)
def test_remnants_match_the_deleted_entries_of_the_scenario(real_image, name: str) -> None:
    """T004, FR-010: number and name as the deleted entries of the scenario file."""
    image = real_image(name)
    _result, table = _table(image.path)
    expected = sorted((d["number"], d["name"]) for d in image.expected["scenario_values"]["deleted"])
    assert [(d.partition_number, d.partition_name) for d in table.deleted] == expected


# --- Spec 030: sparse copies of real images ---------------------------------

def test_copy_sparse_keeps_content_and_size_and_leaves_holes(tmp_path: Path) -> None:
    """Spec 030 research R3: a copy of a real image is identical and takes hardly any space."""
    (tmp_path / "source").mkdir()
    source = real_images.unpack("klein", tmp_path / "source")
    target = tmp_path / "copy" / source.name
    target.parent.mkdir()
    assert real_images.copy_sparse(source, target) == target
    assert target.read_bytes() == source.read_bytes()
    assert target.stat().st_size == source.stat().st_size
    if _small_files_have_holes(target):
        assert target.stat().st_blocks * 512 < target.stat().st_size // 4


def test_copy_sparse_keeps_a_non_zero_end(tmp_path: Path) -> None:
    """The last bytes are written even if they follow a hole and end inside a chunk."""
    source = tmp_path / "source.bin"
    data = bytes(200_000) + b"\x01\x02\x03"
    source.write_bytes(data)
    target = real_images.copy_sparse(source, tmp_path / "target.bin")
    assert target.read_bytes() == data


def test_copy_sparse_keeps_a_zero_end(tmp_path: Path) -> None:
    """A file that ends in zeros keeps its full size."""
    source = tmp_path / "source.bin"
    data = b"\x01" + bytes(300_000)
    source.write_bytes(data)
    target = real_images.copy_sparse(source, tmp_path / "target.bin")
    assert target.read_bytes() == data


def test_copy_sparse_never_writes_into_test_data(tmp_path: Path) -> None:
    source = tmp_path / "source.bin"
    source.write_bytes(b"x")
    with pytest.raises(AssertionError, match="test_data"):
        real_images.copy_sparse(source, real_images.REAL_DIR / "never.bin")
    assert not (real_images.REAL_DIR / "never.bin").exists()
