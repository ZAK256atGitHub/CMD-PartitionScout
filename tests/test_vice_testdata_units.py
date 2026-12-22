"""Parts of the test data generator that run without VICE (Spec 021)."""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

import pytest

from lun_fixtures import build_dhd, system, write_lun
from test_analysis_log import analyse
from tools.vice_testdata.evaluate import evaluate
from tools.vice_testdata.manifest import (
    Manifest,
    ManifestEntry,
    ManifestError,
    describe_ranges,
    diff_ranges,
    pack_xz,
    stable_json_text,
    verify_entry,
)

REPO = Path(__file__).resolve().parent.parent


# --- evaluate (T004) ---------------------------------------------------------

def _set(tmp_path: Path, name: str = "set.dhd") -> Path:
    tmp_path.mkdir(parents=True, exist_ok=True)
    dhd = build_dhd(
        tmp_path / name, blocks=256,
        partitions=[system(144), (0x01, "WORK", 144, 64), (0x04, "D81", 208, 3200)],
        drive_map=[(0, 0, 0), (0, 1, 256)], table_end=512,
    )
    write_lun(dhd, 0, 1, 128 * 512)
    return dhd


def test_evaluate_reflects_the_analysis_of_the_app(tmp_path: Path) -> None:
    dhd = _set(tmp_path)
    result = evaluate(dhd)
    log, sources = analyse(dhd)

    expected_partitions = tuple(
        (p.partition_number, p.partition_name, p.partition_type_name, p.start_scsi_blocks,
         p.size_scsi_blocks, p.extends_beyond_file_end)
        for p in sources["table"].partitions
    )
    assert result.partitions == expected_partitions
    assert result.x_blocks == 0
    assert result.slots == tuple(
        (s.slot, s.raw_byte, s.status, s.start_block) for s in sources["dev_block"].slots
    )
    assert [d[5] for d in result.disks] == [tuple(n.short for n in l.notes) for l in sources["layouts"]]
    hints = [entry.text for step in log.steps for entry in step.entries if entry.severity == "hint"]
    assert list(result.hint_texts()) == [t for t in hints]


def test_evaluate_is_independent_of_the_folder(tmp_path: Path) -> None:
    first = _set(tmp_path / "a")
    second = tmp_path / "b" / "set.dhd"
    second.parent.mkdir()
    for path in first.parent.iterdir():
        shutil.copyfile(path, second.parent / path.name)
    assert evaluate(first) == evaluate(second)


def test_evaluate_without_signature(tmp_path: Path) -> None:
    plain = build_dhd(tmp_path / "plain.dhd", blocks=16, signature=False)
    result = evaluate(plain)
    assert result.x_blocks is None
    assert result.partitions == ()
    assert result.config_block_range is None
    assert result.system_partition_end is None


def test_evaluate_table_sectors_and_system_end(tmp_path: Path) -> None:
    result = evaluate(_set(tmp_path))
    assert result.table_sector_offsets == (0x800,)
    assert result.system_partition_end == 144 * 512
    assert result.config_block_range == (0x400, 0x600)


# --- manifest (T008) ---------------------------------------------------------

def _entry(**changes) -> ManifestEntry:
    values = dict(
        scenario="leer", description="Nur HD-DOS", vice_version="3.9.0.0", created="2026-12-16",
        image="leer.dhd.xz", size_bytes=16, sha256_raw="a" * 64, sha256_scrubbed="b" * 64,
        zero_ranges=((0, 4), (8, 12)),
    )
    values.update(changes)
    return ManifestEntry(**values)


def test_manifest_round_trip_is_byte_identical(tmp_path: Path) -> None:
    path = tmp_path / "manifest.json"
    manifest = Manifest(scenarios={"zz": _entry(scenario="zz"), "leer": _entry()})
    manifest.dump(path)
    text = path.read_text(encoding="utf-8")
    assert text.endswith("}\n") and text.index('"leer"') < text.index('"zz"')
    assert '\n  "format": 1' in text

    loaded = Manifest.load(path)
    assert loaded.scenarios["leer"] == _entry()
    loaded.dump(path)
    assert path.read_text(encoding="utf-8") == text


def test_manifest_rejects_entry_without_required_field() -> None:
    data = _entry().to_json()
    del data["sha256_scrubbed"]
    with pytest.raises(ManifestError):
        ManifestEntry.from_json("leer", data)


def test_missing_manifest_is_empty(tmp_path: Path) -> None:
    assert Manifest.load(tmp_path / "manifest.json").scenarios == {}


def test_stable_json_text_is_sorted_and_utf8() -> None:
    assert stable_json_text({"b": "ä", "a": [1]}) == '{\n  "a": [\n    1\n  ],\n  "b": "ä"\n}\n'


def test_diff_ranges_and_description() -> None:
    a = bytes(100)
    b = bytearray(a)
    b[3] = 1
    b[4] = 1
    b[50] = 7
    assert diff_ranges(a, bytes(b)) == ((3, 5), (50, 51))
    assert diff_ranges(a, a + b"x") == ((100, 101),)
    many = tuple((i * 2, i * 2 + 1) for i in range(25))
    text = describe_ranges(many)
    assert text.count("–") == 20 and text.endswith("und 5 weitere")


def test_verify_entry_checks_hash_size_and_zero_ranges(tmp_path: Path) -> None:
    import hashlib

    data = bytes(4) + b"abcd" + bytes(4) + b"efgh"
    (tmp_path / "leer.dhd.xz").write_bytes(pack_xz(data))
    entry = _entry(sha256_scrubbed=hashlib.sha256(data).hexdigest())
    assert verify_entry(tmp_path, entry) == data

    with pytest.raises(ManifestError, match="SHA-256"):
        verify_entry(tmp_path, _entry())
    bad = _entry(sha256_scrubbed=entry.sha256_scrubbed, zero_ranges=((0, 6),))
    with pytest.raises(ManifestError, match="nicht genullt"):
        verify_entry(tmp_path, bad)


# --- scenarios (T014) --------------------------------------------------------

from tools.vice_testdata.scenario import (  # noqa: E402
    SCENARIO_DIR,
    ScenarioError,
    ScenarioPartition,
    scenario_from_dict,
)


def _scenario(**changes):
    data = {
        "description": "Test",
        "image_size": "32 MiB",
        "partition": [{"number": 3, "name": "WORK", "type": "native", "blocks": 512},
                      {"number": 1, "name": "D41", "type": "1541"}],
    }
    data.update(changes)
    return data


def test_valid_scenario() -> None:
    scenario = scenario_from_dict(_scenario(expected_hints=["reicht"]), "alle_typen")
    assert scenario.name == "alle_typen"
    assert scenario.image_size_bytes == 33554432
    assert scenario.partitions == (ScenarioPartition(3, "WORK", "native", 512), ScenarioPartition(1, "D41", "1541"))
    assert scenario.expected_hints == ("reicht",)
    assert scenario.vice_fixed_size == 0


@pytest.mark.parametrize("changes, field", [
    ({"partition": [{"number": 1, "name": "X", "type": "1601"}]}, "partition[0].type"),
    ({"partition": [{"number": 0, "name": "X", "type": "1541"}]}, "partition[0].number"),
    ({"partition": [{"number": 255, "name": "X", "type": "1541"}]}, "partition[0].number"),
    ({"partition": [{"number": 1, "name": "X", "type": "1541"}, {"number": 1, "name": "Y", "type": "1541"}]},
     "partition[1].number"),
    ({"partition": [{"number": 1, "name": "A" * 17, "type": "1541"}]}, "partition[0].name"),
    ({"partition": [{"number": 1, "name": "klein", "type": "1541"}]}, "partition[0].name"),
    ({"partition": [{"number": 1, "name": "X", "type": "1541", "blocks": 256}]}, "partition[0].blocks"),
    ({"partition": [{"number": 1, "name": "X", "type": "native", "blocks": 300}]}, "partition[0].blocks"),
    ({"partition": [{"number": 1, "name": "X", "type": "native"}]}, "partition[0].blocks"),
    ({"image_size": 1000}, "image_size"),
    ({"image_size": "3 GB"}, "image_size"),
    ({"description": " "}, "description"),
    ({"disk_size": "1 MiB"}, "disk_size"),
    ({"expect_beyond_end": "ja"}, "expect_beyond_end"),
])
def test_invalid_scenario_names_file_and_field(changes, field) -> None:
    with pytest.raises(ScenarioError) as error:
        scenario_from_dict(_scenario(**changes), "test", "test.toml")
    assert error.value.source == "test.toml"
    assert error.value.field == field


def test_scenario_name_comes_from_the_file_name() -> None:
    with pytest.raises(ScenarioError):
        scenario_from_dict(_scenario(), "Alle Typen")


def test_disk_size_sets_the_vice_fixed_size() -> None:
    scenario = scenario_from_dict(_scenario(image_size="1 MiB", disk_size="8 MiB"), "x")
    assert scenario.vice_fixed_size == 8 * 1024 * 1024


@pytest.mark.skipif(sys.version_info < (3, 11), reason="Werkzeug benötigt Python ≥ 3.11")
def test_all_scenario_files_load() -> None:
    from tools.vice_testdata.scenario import load_all

    scenarios = load_all()
    assert set(scenarios) == {path.stem for path in SCENARIO_DIR.glob("*.toml")}
    assert {"leer", "alle_typen", "volle_tabelle", "hinter_dateiende"} <= set(scenarios)


# --- screen (T015) ------------------------------------------------------------

from tools.vice_testdata.screen import ScreenTimeout, decode_screen, wait_for  # noqa: E402


def _raw_screen(lines: dict[int, str], inverse_row: int | None = None) -> bytes:
    raw = bytearray(b" " * 1000)
    for row, text in lines.items():
        for column, char in enumerate(text):
            code = ord(char) - 64 if "A" <= char <= "Z" else ord(char)
            raw[row * 40 + column] = code | (0x80 if row == inverse_row and char != " " else 0)
    return bytes(raw)


def test_decode_screen_text_and_inverse() -> None:
    screen = decode_screen(_raw_screen({0: "READY.", 3: " 001 NATV"}, inverse_row=3))
    assert len(screen.lines) == 25
    assert screen.lines[0] == "READY."
    assert screen.lines[1] == ""
    assert "READY." in screen
    assert screen.lines[3] == " 001 NATV"
    assert screen.inverse_text(3) == "001NATV"
    assert screen.inverse_text(0) == ""
    assert decode_screen(bytes([0, 27, 28, 29, 30, 31] + [32] * 994)).lines[0] == "@[£]^<"


def test_wait_for_polls_until_predicate() -> None:
    screens = [decode_screen(_raw_screen({0: "LOADING"})), decode_screen(_raw_screen({0: "READY."}))]
    reads = []

    def read():
        reads.append(1)
        return screens[min(len(reads) - 1, 1)]

    result = wait_for(read, lambda s: "READY." in s, 5, "READY", sleep=lambda _: None)
    assert result.lines[0] == "READY." and len(reads) == 2


def test_wait_for_times_out_with_screen_text() -> None:
    now = [0.0]

    def clock():
        now[0] += 1
        return now[0]

    with pytest.raises(ScreenTimeout) as error:
        wait_for(lambda: decode_screen(_raw_screen({0: "?SYNTAX  ERROR"})), lambda s: False, 3, "READY",
                 clock=clock, sleep=lambda _: None)
    assert "?SYNTAX  ERROR" in error.value.text


# --- directory list and expected values (T016) ---------------------------------

from tools.vice_testdata.expected import (  # noqa: E402
    C64Partition,
    ExpectedError,
    app_type,
    build_expected,
    parse_basic_listing,
)


def _listing(entries: list[tuple[int, bytes]], start: int = 0x0801) -> bytes:
    data = bytearray()
    for number, content in entries:
        line = content + b"\x00"
        link = start + len(data) + 4 + len(line)
        data += link.to_bytes(2, "little") + number.to_bytes(2, "little") + line
    return bytes(data + b"\x00\x00")


def test_parse_basic_listing_skips_header() -> None:
    ram = _listing([
        (255, b'\x12"CMD HD          " HD 1H'),
        (0, b'   "SYSTEM"           SYS  '),
        (1, b'   "WORK"             NAT  '),
        (12, b'  "D81"              1581 '),
    ])
    assert parse_basic_listing(ram) == (
        C64Partition(0, "SYSTEM", "SYS"), C64Partition(1, "WORK", "NAT"), C64Partition(12, "D81", "1581"),
    )


def test_parse_basic_listing_of_full_table() -> None:
    entries = [(255, b'\x12"CMD HD" HD 1H')] + [(n, b' "P%03d" NAT' % n) for n in range(255)]
    partitions = parse_basic_listing(_listing(entries))
    assert len(partitions) == 255
    assert partitions[-1] == C64Partition(254, "P254", "NAT")


def test_unknown_type_text_is_an_error() -> None:
    assert app_type("SYS") == "Systempartition"
    with pytest.raises(ExpectedError):
        app_type("XYZ")


def test_expected_json_keeps_c64_and_scenario_values_apart() -> None:
    scenario = scenario_from_dict(_scenario(expected_hints=["Dateiende"]), "x")
    listing = (C64Partition(0, "SYSTEM", "SYS"), C64Partition(3, "WORK", "SYS"), C64Partition(9, "EXTRA", "SYS"))
    data = build_expected(scenario, "73, CMD HD DOS V1.92, 00, 00", listing)
    assert data["c64"]["partitions"][1] == {"number": 3, "name": "WORK", "type_text": "SYS"}
    assert data["c64"]["drive_status"].startswith("73")
    assert data["scenario_values"]["partitions"][0] == {"number": 3, "name": "WORK", "type": "native", "blocks": 512}
    assert data["scenario_values"]["expected_hints"] == ["Dateiende"]
    assert data["deviations"] == ["Partition 1 fehlt in $=P", "Partition 9 'EXTRA' steht in $=P, aber nicht im Szenario"]
    assert stable_json_text(data) == stable_json_text(build_expected(scenario, "73, CMD HD DOS V1.92, 00, 00", listing))


# --- settings (T017, T045) ----------------------------------------------------

from tools.vice_testdata.config import (  # noqa: E402
    SettingsError,
    check_prerequisites,
    settings_from_dict,
)


def test_settings_defaults_and_values(tmp_path: Path) -> None:
    settings = settings_from_dict({}, env={})
    assert settings.click_drive_led == (327, 643)
    assert settings.system_disk is None
    data = {"hd_system": {"system_disk": str(tmp_path / "sys.d64")}, "click": {"config_item": [10, 20]}}
    settings = settings_from_dict(data, env={})
    assert settings.system_disk == tmp_path / "sys.d64"
    assert settings.click_config_item == (10, 20)


def test_environment_overrides_file(tmp_path: Path) -> None:
    data = {"hd_system": {"system_disk": "/a.d64"}, "click": {"drive_led": [1, 2]}}
    env = {"CMDPS_VICE_HD_SYSTEM_SYSTEM_DISK": str(tmp_path / "b.d64"), "CMDPS_VICE_CLICK_DRIVE_LED": "500,670"}
    settings = settings_from_dict(data, env=env)
    assert settings.system_disk == tmp_path / "b.d64"
    assert settings.click_drive_led == (500, 670)


@pytest.mark.parametrize("data", [
    {"click": {"config_item": [1024, 10]}},
    {"click": {"drive_led": "abc"}},
    {"hd_system": {"system_disk_drive_type": 1571}},
    {"paths": {"workdir": str(REPO / "test_data" / "work")}},
])
def test_invalid_settings(data) -> None:
    with pytest.raises(SettingsError):
        settings_from_dict(data, env={})


def test_check_prerequisites_lists_every_missing_item(tmp_path: Path) -> None:
    data = {
        "vice": {"x64sc": str(tmp_path / "x64sc"), "user_rom_dir": str(tmp_path / "roms")},
        "paths": {"xvfb": str(tmp_path / "Xvfb")},
        "hd_system": {"system_disk": str(tmp_path / "sys.d64")},
    }
    settings = settings_from_dict(data, env={})
    problems = check_prerequisites(settings, library_check=lambda name: False)
    whats = [problem.what for problem in problems]
    assert whats[:2] == ["VICE (x64sc)", "Xvfb"]
    assert "ROM DRIVES/bootromCMDHD-v2-80.bin" in whats and "ROM DRIVES/dos1541ii-251968-03.bin" in whats
    assert "HD-System-Disk" in whats and "Bibliothek libXtst" in whats
    assert all(problem.hint for problem in problems)

    for program in ("x64sc", "Xvfb"):
        (tmp_path / program).write_text("#!/bin/sh\n", encoding="utf-8")
        (tmp_path / program).chmod(0o755)
    for rom in ("C64/kernal-901227-03.bin", "C64/basic-901226-01.bin", "C64/chargen-901225-01.bin",
                "DRIVES/bootromCMDHD-v2-80.bin", "DRIVES/dos1541ii-251968-03.bin"):
        (tmp_path / "roms" / rom).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / "roms" / rom).write_bytes(b"")
    (tmp_path / "sys.d64").write_bytes(b"")
    assert check_prerequisites(settings, library_check=lambda name: True) == []


# --- hangs in HD-Tools (research R11) -----------------------------------------

def test_hang_while_reading_the_table_raises_hang_error_before_any_input() -> None:
    from tools.vice_testdata import hdtools
    from tools.vice_testdata.scenario import ScenarioPartition
    from tools.vice_testdata.screen import ScreenTimeout

    class HangingSession:
        def __init__(self) -> None:
            self.typed: list[str] = []
            self.timeouts: list[float] = []

        def type(self, keys: str) -> None:
            self.typed.append(keys)

        def wait(self, predicate, what, timeout):
            self.timeouts.append(timeout)
            raise ScreenTimeout(what, "READING PARTITION TABLE", timeout)

    session = HangingSession()
    with pytest.raises(hdtools.HangError, match="Partition 5"):
        hdtools.create_partition(session, ScenarioPartition(5, "P005", "native", 256), {0, 1, 2, 3, 4})
    # Only "Create" was chosen; nothing was typed that could write the table.
    assert session.typed == ["4"]
    assert session.timeouts == [hdtools.HANG_TIMEOUT]


class _FakeMonitor:
    """Monitor stand-in with 64 KiB of C64 memory."""

    def __init__(self, code: bytes) -> None:
        self.ram = bytearray(0x10000)
        self.ram[0x5042:0x5042 + len(code)] = code
        self.resumed = 0

    def mem_get(self, start: int, end: int, memspace: int = 0) -> bytes:
        return bytes(self.ram[start:end + 1])

    def mem_set(self, start: int, data: bytes, memspace: int = 0) -> None:
        self.ram[start:start + len(data)] = data

    def resume(self) -> None:
        self.resumed += 1


def test_hdtools_patch_sets_secondary_address_6f() -> None:
    from types import SimpleNamespace

    from tools.vice_testdata import hdtools

    monitor = _FakeMonitor(hdtools.HDTOOLS_TKSA_ORIGINAL)
    hdtools.patch_hdtools(SimpleNamespace(active_monitor=monitor))
    assert bytes(monitor.ram[0x5042:0x5047]) == bytes([0xA9, 0x6F, 0x20, 0x96, 0xFF])
    assert monitor.resumed == 1


def test_hdtools_patch_refuses_unknown_code() -> None:
    from types import SimpleNamespace

    from tools.vice_testdata import hdtools

    monitor = _FakeMonitor(bytes([0xA9, 0x0E, 0x20, 0x96, 0xFF]))
    with pytest.raises(hdtools.HdToolsError, match="andere Version"):
        hdtools.patch_hdtools(SimpleNamespace(active_monitor=monitor))
    assert bytes(monitor.ram[0x5042:0x5047]) == bytes([0xA9, 0x0E, 0x20, 0x96, 0xFF])
    assert monitor.resumed == 1


def test_missing_or_extra_partitions_are_reported() -> None:
    from tools.vice_testdata.expected import C64Partition, missing_or_extra
    from tools.vice_testdata.scenario import ScenarioPartition

    class FakeScenario:
        partitions = (ScenarioPartition(1, "A", "native", 256), ScenarioPartition(2, "B", "1581"))

    complete = [C64Partition(0, "SYSTEM", "SYS"), C64Partition(1, "A", "NAT"), C64Partition(2, "B", "81")]
    assert missing_or_extra(FakeScenario, complete, [0, 1, 2]) == []
    # No-warp run of 15.12.2026: HD-Tools reported success, but nothing reached the image.
    only_system = [C64Partition(0, "SYSTEM", "SYS")]
    assert missing_or_extra(FakeScenario, only_system, [0]) == [
        "in $=P fehlen: [1, 2]", "in dem Abbild fehlen: [1, 2]",
    ]
    extra = complete + [C64Partition(9, "X", "NAT")]
    assert missing_or_extra(FakeScenario, extra, [0, 1, 2]) == ["in $=P zusätzlich: [9]"]


# --- Spec 022: steps and deleted partitions -----------------------------------

@pytest.mark.skipif(sys.version_info < (3, 11), reason="Werkzeug benötigt Python ≥ 3.11")
@pytest.mark.parametrize("name", sorted(Manifest.load(REPO / "test_data" / "real" / "manifest.json").scenarios))
def test_build_expected_reproduces_checked_in_values(name: str) -> None:
    """Spec 022 research R5: earlier expected.json files stay byte-identical."""
    import json

    from tools.vice_testdata.expected import C64Partition, build_expected
    from tools.vice_testdata.scenario import load_scenario

    path = REPO / "test_data" / "real" / f"{name}.expected.json"
    text = path.read_text(encoding="utf-8")
    stored = json.loads(text)
    scenario = load_scenario(SCENARIO_DIR / f"{name}.toml")
    listing = tuple(C64Partition(p["number"], p["name"], p["type_text"]) for p in stored["c64"]["partitions"])
    drives = stored["c64"].get("drives")
    table = None if drives is None else tuple(tuple(d) for d in drives)
    assert stable_json_text(build_expected(scenario, stored["c64"]["drive_status"], listing, table)) == text


def _steps_scenario(*steps, **changes):
    data = {"description": "Test", "image_size": "32 MiB", "step": list(steps)}
    data.update(changes)
    return data


def _create(number, name, kind="1541", **extra):
    return {"action": "create", "number": number, "name": name, "type": kind, **extra}


def _delete(number, **extra):
    return {"action": "delete", "number": number, **extra}


GELOESCHT_STEPS = (
    _create(1, "ERSTE"), _create(2, "MITTE", "native", blocks=512), _create(3, "DRITTE", "1581"),
    _create(4, "VIERTE", "1571"), _create(5, "LETZTE"),
    _delete(2), _delete(5), _delete(3),
    _create(2, "NEU2", "1581"), _create(6, "NEU6", "native", blocks=256),
)


def test_steps_scenario_plays_the_steps() -> None:
    from tools.vice_testdata.scenario import DeletedEntry, ScenarioStep

    scenario = scenario_from_dict(_steps_scenario(*GELOESCHT_STEPS), "geloescht")
    assert scenario.uses_steps
    assert len(scenario.steps) == 10
    assert scenario.steps[0] == ScenarioStep("create", 1, "ERSTE", "1541")
    assert scenario.steps[1].partition == ScenarioPartition(2, "MITTE", "native", 512)
    # When deleting, the loader sets the name from the state.
    assert scenario.steps[5] == ScenarioStep("delete", 2, "MITTE")
    assert scenario.steps[7] == ScenarioStep("delete", 3, "DRITTE")
    # Final state in creation order; the reused 2 is in use, not deleted.
    assert [(p.number, p.name) for p in scenario.partitions] == [(1, "ERSTE"), (4, "VIERTE"), (2, "NEU2"), (6, "NEU6")]
    assert scenario.deleted == (DeletedEntry(3, "DRITTE"), DeletedEntry(5, "LETZTE"))


def test_partition_file_is_a_sequence_of_create_steps() -> None:
    scenario = scenario_from_dict(_scenario(), "x")
    assert not scenario.uses_steps
    assert [(s.action, s.number) for s in scenario.steps] == [("create", 3), ("create", 1)]
    assert [s.partition for s in scenario.steps] == list(scenario.partitions)
    assert scenario.deleted == ()


def test_deleting_again_keeps_the_latest_name() -> None:
    from tools.vice_testdata.scenario import DeletedEntry

    scenario = scenario_from_dict(_steps_scenario(_create(1, "ALT"), _delete(1), _create(1, "NEU"), _delete(1)), "x")
    assert scenario.partitions == ()
    assert scenario.deleted == (DeletedEntry(1, "NEU"),)


@pytest.mark.parametrize("steps, changes, field, reason", [
    ((_create(1, "A"), {"number": 1}), {}, "step[1].action", "create oder delete"),
    ((_create(1, "A"), {"action": "rename", "number": 1}), {}, "step[1].action", "create oder delete"),
    (("delete 1",), {}, "step[0]", "Tabelle"),
    ((_create(1, "A"), _delete(1, name="A")), {}, "step[1]", "unbekannte Schlüssel"),
    ((_create(1, "A"), _delete(0)), {}, "step[1].number", "Systempartition 0"),
    ((_create(1, "A"), _delete(2)), {}, "step[1].number", "nicht belegt"),
    ((_create(1, "A"), _delete(1), _delete(1)), {}, "step[2].number", "nicht belegt"),
    ((_create(1, "A"), _create(1, "B")), {}, "step[1].number", "schon belegt"),
    ((_create(1, "A"), _delete(255)), {}, "step[1].number", "1–254"),
    ((_create(255, "A"),), {}, "step[0].number", "1–254"),
    ((_create(1, "klein"),), {}, "step[0].name", "1–16 Zeichen"),
    ((_create(1, "A", "native"),), {}, "step[0].blocks", "Vielfaches"),
    ((_create(1, "A"), _delete(1)), {"expect_beyond_end": True}, "expect_beyond_end", "mindestens eine Partition"),
    ((_create(1, "A"),), {"partition": [{"number": 2, "name": "B", "type": "1541"}]}, "(Datei)", "entweder"),
    ((), {"step": "x"}, "step", "Liste"),
])
def test_invalid_steps_name_file_step_and_reason(steps, changes, field, reason) -> None:
    with pytest.raises(ScenarioError) as error:
        scenario_from_dict(_steps_scenario(*steps, **changes), "test", "test.toml")
    assert (error.value.source, error.value.field) == ("test.toml", field)
    assert reason in error.value.reason


def test_expected_json_lists_steps_and_deleted_entries_only_for_step_scenarios() -> None:
    scenario = scenario_from_dict(_steps_scenario(*GELOESCHT_STEPS), "geloescht")
    listing = (C64Partition(0, "SYSTEM", "SYS"), C64Partition(1, "ERSTE", "41"), C64Partition(2, "NEU2", "81"),
               C64Partition(4, "VIERTE", "71"), C64Partition(6, "NEU6", "NAT"))
    data = build_expected(scenario, "73, CMD HD DOS V1.92, 00, 00", listing)
    values = data["scenario_values"]
    assert values["steps"][1] == {"action": "create", "number": 2, "name": "MITTE", "type": "native", "blocks": 512}
    assert values["steps"][5] == {"action": "delete", "number": 2, "name": "MITTE"}
    assert values["deleted"] == [{"number": 3, "name": "DRITTE"}, {"number": 5, "name": "LETZTE"}]
    assert [p["number"] for p in values["partitions"]] == [1, 4, 2, 6]
    assert data["deviations"] == []

    plain = build_expected(scenario_from_dict(_scenario(), "x"), "73", listing)
    assert "steps" not in plain["scenario_values"] and "deleted" not in plain["scenario_values"]


def test_missing_or_extra_compares_with_the_final_state() -> None:
    from tools.vice_testdata.expected import missing_or_extra

    scenario = scenario_from_dict(_steps_scenario(_create(1, "A"), _create(2, "B"), _delete(2)), "x")
    listing = [C64Partition(0, "SYSTEM", "SYS"), C64Partition(1, "A", "41")]
    assert missing_or_extra(scenario, listing, [0, 1]) == []
    still_there = listing + [C64Partition(2, "B", "41")]
    assert missing_or_extra(scenario, still_there, [0, 1, 2]) == [
        "in $=P zusätzlich: [2]", "in dem Abbild zusätzlich: [2]",
    ]


def test_used_steps_counts_only_occupied_numbers() -> None:
    from tools.vice_testdata.hdtools import _used_steps

    used = {0, 1, 4, 6, 9}
    assert _used_steps(1, 1, used) == ""
    assert _used_steps(1, 6, used) == "++"
    assert _used_steps(1, 9, used) == "+++"
    assert _used_steps(9, 4, used) == "--"


class _StepRecorder:
    """Stand-in for HD-Tools in run_steps: records calls, raises errors on request."""

    def __init__(self, failures: dict[int, list[Exception]]) -> None:
        self.failures = failures  # Call number (from 0) -> error
        self.calls: list[tuple[str, int, frozenset[int]]] = []
        self.done: list[tuple[str, int]] = []
        self.sessions = 0
        self.left = 0

    def _call(self, action: str, number: int, used) -> dict[str, float]:
        index = len(self.calls)
        self.calls.append((action, number, frozenset(used)))
        if index in self.failures:
            raise self.failures[index]
        self.done.append((action, number))
        return {"lesen": 0.0}

    def create(self, session, partition, used):
        return self._call("create", partition.number, used)

    def delete(self, session, number, name, used):
        return self._call("delete", number, used)

    def open(self):
        import contextlib

        @contextlib.contextmanager
        def session():
            self.sessions += 1
            yield object()
        return session()

    def leave(self, session) -> None:
        self.left += 1


def _run_steps(monkeypatch, failures):
    from tools.vice_testdata import build, hdtools

    recorder = _StepRecorder(failures)
    monkeypatch.setattr(hdtools, "create_partition", recorder.create)
    monkeypatch.setattr(hdtools, "delete_partition", recorder.delete)
    monkeypatch.setattr(hdtools, "leave_hdtools", recorder.leave)
    scenario = scenario_from_dict(_steps_scenario(*GELOESCHT_STEPS), "geloescht")
    lines: list[str] = []
    restarts = build.run_steps(scenario.steps, recorder.open, lines.append)
    return recorder, restarts, lines


def test_run_steps_continues_with_the_same_step_after_a_hang(monkeypatch) -> None:
    from tools.vice_testdata import hdtools

    # Call 2 (create 3) and call 7 (delete 5, after a repeated call) hang.
    recorder, restarts, lines = _run_steps(monkeypatch, {2: hdtools.HangError("hängt"), 7: hdtools.HangError("hängt")})
    expected = [("create", 1), ("create", 2), ("create", 3), ("create", 4), ("create", 5),
                ("delete", 2), ("delete", 5), ("delete", 3), ("create", 2), ("create", 6)]
    assert recorder.done == expected  # every step exactly once, in file order
    assert restarts == 2 and recorder.sessions == 3 and recorder.left == 1
    assert recorder.calls[2][:2] == recorder.calls[3][:2] == ("create", 3)
    assert recorder.calls[7][:2] == recorder.calls[8][:2] == ("delete", 5)
    # The set of used numbers is right at every call.
    assert recorder.calls[6] == ("delete", 2, frozenset({0, 1, 2, 3, 4, 5}))
    assert recorder.calls[10] == ("create", 2, frozenset({0, 1, 4}))
    assert recorder.calls[11] == ("create", 6, frozenset({0, 1, 2, 4}))
    assert "Partition 2 'MITTE' gelöscht [6/10]" in "\n".join(lines)
    assert sum("VICE wird neu gestartet" in line for line in lines) == 2


def test_run_steps_gives_up_after_too_many_hangs(monkeypatch) -> None:
    from tools.vice_testdata import build, hdtools

    failures = {i: hdtools.HangError("hängt") for i in range(build.MAX_HANG_RESTARTS + 1)}
    with pytest.raises(hdtools.HangError):
        _run_steps(monkeypatch, failures)


def test_run_steps_does_not_restart_after_other_errors(monkeypatch) -> None:
    from tools.vice_testdata import hdtools

    with pytest.raises(hdtools.HdToolsError, match="falscher Name"):
        _run_steps(monkeypatch, {5: hdtools.HdToolsError("falscher Name")})


class _DeleteSession:
    """Stand-in session for the delete dialog: shows the line of the number just chosen."""

    def __init__(self, used: set[int], shown_name: dict[int, str], hang: bool = False) -> None:
        from tools.vice_testdata import hdtools

        self.hd = hdtools
        self.used = sorted(n for n in used if n)
        self.shown_name = shown_name
        self.hang = hang
        self.typed: list[str] = []
        self.current = self.used[0]
        self.state = "menu"

    def _screen(self):
        from tools.vice_testdata.screen import Screen

        lines = []
        if self.state in ("select", "question", "after_n"):
            name = self.shown_name[self.current].ljust(16, ".")
            lines.append(f"   .{self.current:3d}.{name}.  684.1541.")
        lines.append({"menu": self.hd.MENU_TEXT, "select": "OR PRESS (RETURN) TO SELECT",
                      "question": self.hd.DELETE_QUESTION, "deleted": self.hd.DELETED_TEXT,
                      "after_n": "PRESS ANY KEY TO CONTINUE..."}[self.state])
        return Screen(tuple(lines), tuple("" for _ in lines))

    def type(self, keys: str) -> None:
        self.typed.append(keys)
        for key in keys:
            if key == "5":
                self.state = "select"
            elif key == "+":
                self.current = self.used[self.used.index(self.current) + 1]
            elif key == "-":
                self.current = self.used[self.used.index(self.current) - 1]
            elif key == "\r":
                self.state = "question"
            elif key == "Y":
                self.state = "deleted"
            elif key == "N":
                self.state = "after_n"
            elif key == " ":
                self.state = "menu"

    def screen(self):
        return self._screen()

    def wait(self, predicate, what, timeout):
        from tools.vice_testdata.screen import ScreenTimeout

        screen = self._screen()
        if self.hang or not predicate(screen):
            raise ScreenTimeout(what, screen.text, timeout)
        return screen

    def wait_text(self, text, timeout=30.0):
        return self.wait(lambda s: text in s, text, timeout)

    def settle(self, seconds=0.3) -> None:
        pass


NAMES = {1: "ERSTE", 2: "MITTE", 4: "VIERTE", 5: "LETZTE"}


def test_delete_partition_selects_checks_and_confirms(monkeypatch) -> None:
    from tools.vice_testdata import hdtools

    monkeypatch.setattr(hdtools, "WARP", True)
    session = _DeleteSession({0, 1, 2, 4, 5}, NAMES)
    phases = hdtools.delete_partition(session, 4, "VIERTE", {0, 1, 2, 4, 5})
    assert session.typed == ["5", "++", "\r", "Y", " "]
    assert set(phases) == {"lesen", "auswählen", "löschen"}
    assert session.state == "menu"


def test_delete_partition_answers_n_when_the_name_differs(monkeypatch) -> None:
    from tools.vice_testdata import hdtools

    monkeypatch.setattr(hdtools, "WARP", True)
    session = _DeleteSession({0, 1, 2}, {1: "ERSTE", 2: "ANDERS"})
    with pytest.raises(hdtools.HdToolsError, match="nichts gelöscht"):
        hdtools.delete_partition(session, 2, "MITTE", {0, 1, 2})
    assert "Y" not in session.typed
    assert session.typed[-1] == "N"


def test_hang_before_the_selection_raises_hang_error_before_any_input() -> None:
    from tools.vice_testdata import hdtools

    session = _DeleteSession({0, 1, 2}, {1: "ERSTE", 2: "MITTE"}, hang=True)
    with pytest.raises(hdtools.HangError, match="Partition 2"):
        hdtools.delete_partition(session, 2, "MITTE", {0, 1, 2})
    assert session.typed == ["5"]


# --- Spec 023: start block and disk size -------------------------------------

MIB = 1024 * 1024


@pytest.mark.parametrize("changes, start", [
    ({}, 384),
    ({"start_block": 0}, 0),
    ({"start_block": 128}, 128),
    ({"start_block": 4096}, 4096),
    ({"start_block": 32640, "image_size": "256 MiB"}, 32640),
    ({"image_size": "1 MiB", "disk_size": "8 MiB"}, 384),
])
def test_valid_start_block(changes, start) -> None:
    scenario = scenario_from_dict(_scenario(**changes), "x")
    assert scenario.install_start_block == start
    assert scenario.start_block == changes.get("start_block")


def test_disk_blocks_uses_disk_size_if_set() -> None:
    assert scenario_from_dict(_scenario(), "x").disk_blocks == 65536
    assert scenario_from_dict(_scenario(image_size="1 MiB", disk_size="8 MiB"), "x").disk_blocks == 16384


@pytest.mark.parametrize("changes, field, reason", [
    ({"start_block": "384"}, "start_block", "ganze Zahl"),
    ({"start_block": True}, "start_block", "ganze Zahl"),
    ({"start_block": 100}, "start_block", "Vielfaches von 128"),
    ({"start_block": -128}, "start_block", "0–32640"),
    ({"start_block": 32768, "image_size": "256 MiB"}, "start_block", "0–32640"),
    ({"start_block": 2176, "image_size": "2 MiB"}, "start_block", "2048 Blöcke"),
    ({"image_size": "1 MiB"}, "image_size", "2048 Blöcke"),
    ({"image_size": "1 MiB", "disk_size": "1 MiB"}, "disk_size", "2048 Blöcke"),
])
def test_invalid_start_block_names_file_field_and_reason(changes, field, reason) -> None:
    with pytest.raises(ScenarioError) as error:
        scenario_from_dict(_scenario(**changes), "test", "test.toml")
    assert (error.value.source, error.value.field) == ("test.toml", field)
    assert reason in error.value.reason


def test_start_block_works_with_steps() -> None:
    data = {"description": "Test", "image_size": "32 MiB", "start_block": 0,
            "step": [{"action": "create", "number": 1, "name": "A", "type": "1541"}]}
    scenario = scenario_from_dict(data, "x")
    assert scenario.uses_steps and scenario.install_start_block == 0


def test_expected_json_has_start_block_only_if_the_scenario_sets_it() -> None:
    listing = (C64Partition(0, "SYSTEM", "SYS"), C64Partition(1, "D41", "41"), C64Partition(3, "WORK", "NAT"))
    without = build_expected(scenario_from_dict(_scenario(), "x"), "73, CMD HD DOS V1.92, 00, 00", listing)
    assert "start_block" not in without["scenario_values"]
    for start in (0, 4096):
        data = build_expected(scenario_from_dict(_scenario(start_block=start), "x"), "73", listing)
        assert data["scenario_values"]["start_block"] == start


class _CreateSysSession:
    """Stand-in session for ``create sys`` (Spec 023 research R1)."""

    def __init__(self, total_blocks: int) -> None:
        self.tb = total_blocks
        self.so = 3
        self.state = "ready"
        self.typed: list[str] = []

    def _lines(self) -> tuple[str, ...]:
        if self.state == "ready":
            return ("READY.",)
        if self.state == "intro":
            return ("CREATE SYS V1.12", "PRESS <RETURN> TO CREATE THE NEW SYSTEM")
        if self.state == "start":
            return (f"TOTAL STORAGE = {self.tb} BLOCKS", f"SYSTEM STARTING BLOCK = {self.so * 128} ",
                    " USE + OR - TO CHANGE, RETURN TO ACCEPT.", " (NOTE: DEFAULT IS NORMALLY 384)")
        if self.state == "clear":
            return ("CLEAR AREA BELOW SYSTEM? ",)
        return ("WRITING PARTITION TABLE", "PRESS RESET ON HD TO REBOOT DOS")

    def screen(self):
        from tools.vice_testdata.screen import Screen

        lines = self._lines()
        return Screen(lines, tuple("" for _ in lines))

    def type(self, keys: str) -> None:
        self.typed.append(keys)
        if self.state == "start" and sum(keys.count(k) for k in "+-") > 1:
            raise AssertionError(f"mehrere Tasten auf einmal: {keys!r}")
        if keys == "RUN\r":
            self.state = "intro"
            return
        for key in keys:
            if self.state == "intro" and key == "\r":
                self.state = "start"
            elif self.state == "start" and key == "+":
                self.so += 1
                if self.so == 256 or self.so * 128 > self.tb - 2048:
                    self.so = 0
            elif self.state == "start" and key == "-":
                self.so = max(0, self.so - 1)
            elif self.state == "start" and key == "\r":
                self.state = "clear" if self.so else "done"
            elif self.state == "clear" and key in "YN":
                self.state = "done"

    def wait(self, predicate, what, timeout=30.0):
        from tools.vice_testdata.screen import ScreenTimeout

        screen = self.screen()
        if not predicate(screen):
            raise ScreenTimeout(what, screen.text, timeout)
        return screen

    def wait_text(self, text, timeout=30.0):
        return self.wait(lambda s: text in s, text, timeout)

    def type_and_wait(self, keys, expect, timeout=30.0):
        self.type(keys)
        return self.wait_text(expect, timeout)

    def wait_ready(self, timeout=30.0):
        return self.wait_text("READY.", timeout)


@pytest.mark.parametrize("start, keys", [
    (384, []),
    (0, ["-", "-", "-"]),
    (4096, ["+"] * 29),
])
def test_install_dos_sets_the_start_block(monkeypatch, start, keys) -> None:
    from tools.vice_testdata import hdtools

    monkeypatch.setattr(hdtools, "_load_program", lambda *args, **kwargs: None)
    session = _CreateSysSession(65536)
    hdtools.install_dos(session, start)
    assert session.typed == ["RUN\r", "\r", *keys, "\r", *(["Y"] if start else [])]
    assert session.so * 128 == start and session.state == "done"


@pytest.mark.skipif(sys.version_info < (3, 11), reason="Werkzeug benötigt Python ≥ 3.11")
def test_folgesektoren_leaves_remnants_in_two_following_sectors() -> None:
    """Spec 023 research R6: in use 1, 9, 11; remnants 10, 17, 18, 20."""
    from tools.vice_testdata.scenario import load_scenario

    scenario = load_scenario(SCENARIO_DIR / "folgesektoren.toml")
    assert sorted(p.number for p in scenario.partitions) == [1, 9, 11]
    assert [d.number for d in scenario.deleted] == [10, 17, 18, 20]


# --- Spec 024: several SCSI drives ([[drive]]) --------------------------------

def _drives(*drives, **changes):
    return _scenario(drive=list(drives), **changes)


def test_valid_drives_keep_their_order() -> None:
    """data-model.md ScenarioDrive: order of the file, in_table default true."""
    scenario = scenario_from_dict(_drives({"id": 1, "lun": 0, "size": "3 MiB"},
                                          {"id": 0, "lun": 1, "size": 2 * MIB, "in_table": False}), "x")
    assert [(d.scsi_id, d.lun, d.size_bytes, d.in_table) for d in scenario.drives] == [
        (1, 0, 3 * MIB, True), (0, 1, 2 * MIB, False)]
    assert [d.file_suffix for d in scenario.drives] == ["s10", "s01"]


def test_scenario_without_drives_has_none() -> None:
    assert scenario_from_dict(_scenario(), "x").drives == ()


@pytest.mark.parametrize("drives, field, reason", [
    ([{"id": 7, "lun": 0, "size": "1 MiB"}], "drive[0].id", "7 liegt nicht in 0–6"),
    ([{"id": True, "lun": 0, "size": "1 MiB"}], "drive[0].id", "liegt nicht in 0–6"),
    ([{"id": "1", "lun": 0, "size": "1 MiB"}], "drive[0].id", "liegt nicht in 0–6"),
    ([{"id": 1, "lun": 8, "size": "1 MiB"}], "drive[0].lun", "8 liegt nicht in 0–7"),
    ([{"id": 1, "lun": -1, "size": "1 MiB"}], "drive[0].lun", "-1 liegt nicht in 0–7"),
    ([{"id": 0, "lun": 0, "size": "1 MiB"}], "drive[0]", "ID 0/LUN 0 ist die DHD-Datei selbst"),
    ([{"id": 1, "lun": 0, "size": "1 MiB"}, {"id": 1, "lun": 0, "size": "2 MiB"}], "drive[1]",
     "ID 1/LUN 0 ist doppelt"),
    ([{"id": 1, "lun": 0}], "drive[0].size", "fehlt"),
    ([{"id": 1, "lun": 0, "size": 1000}], "drive[0].size", "kein positives Vielfaches von 512"),
    ([{"id": 1, "lun": 0, "size": "1 GB"}], "drive[0].size", "unbekannte Größe"),
    ([{"id": 1, "lun": 0, "size": "1 MiB", "in_table": "ja"}], "drive[0].in_table", "true oder false erwartet"),
    ([{"id": 1, "lun": 0, "size": "1 MiB", "start": 5}], "drive[0]", "unbekannte Schlüssel"),
    (["s10"], "drive[0]", "Tabelle erwartet"),
])
def test_invalid_drive_names_file_field_and_reason(drives, field, reason) -> None:
    with pytest.raises(ScenarioError) as error:
        scenario_from_dict(_drives(*drives), "test", "test.toml")
    assert (error.value.source, error.value.field) == ("test.toml", field)
    assert reason in error.value.reason


def test_drive_must_be_a_list() -> None:
    with pytest.raises(ScenarioError) as error:
        scenario_from_dict(_scenario(drive={"id": 1}), "test", "test.toml")
    assert error.value.field == "drive"


def test_drives_work_with_steps_and_start_block() -> None:
    data = {"description": "Test", "image_size": "4 MiB", "start_block": 0,
            "drive": [{"id": 1, "lun": 0, "size": "3 MiB"}],
            "step": [{"action": "create", "number": 1, "name": "A", "type": "1541"},
                     {"action": "delete", "number": 1}]}
    scenario = scenario_from_dict(data, "x")
    assert scenario.uses_steps and scenario.install_start_block == 0
    assert [d.file_suffix for d in scenario.drives] == ["s10"]


def _all_drives(count: int) -> list[dict]:
    pairs = [(i, l) for i in range(7) for l in range(8) if (i, l) != (0, 0)]
    return [{"id": i, "lun": l, "size": "1 MiB"} for i, l in pairs[:count]]


def test_at_most_54_further_drives_in_the_table() -> None:
    """The drive map has 55 slots for drives; ID 0/LUN 0 uses the first."""
    drives = _all_drives(54) + [dict(_all_drives(55)[-1], in_table=False)]
    assert len(scenario_from_dict(_drives(*drives), "x").drives) == 55
    with pytest.raises(ScenarioError) as error:
        scenario_from_dict(_drives(*_all_drives(55)), "test", "test.toml")
    assert error.value.field == "drive"
    assert "höchstens 54 weitere Laufwerke in der Laufwerkstabelle" in error.value.reason


# --- Spec 024: manifest with LUN files -----------------------------------------

from tools.vice_testdata.manifest import LunFileEntry  # noqa: E402


def _lun(name: str = "luns.s10.xz", **changes) -> LunFileEntry:
    values = dict(image=name, size_bytes=1024, sha256_raw="c" * 64, sha256_scrubbed="d" * 64)
    values.update(changes)
    return LunFileEntry(**values)


def test_manifest_with_lun_files_round_trip_is_byte_identical(tmp_path: Path) -> None:
    path = tmp_path / "manifest.json"
    entry = _entry(scenario="luns", image="luns.dhd.xz", lun_files=(_lun("luns.s01.xz"), _lun("luns.s10.xz")))
    Manifest(scenarios={"luns": entry, "leer": _entry()}).dump(path)
    text = path.read_text(encoding="utf-8")
    loaded = Manifest.load(path)
    assert loaded.scenarios["luns"] == entry
    assert loaded.scenarios["leer"].lun_files == ()
    loaded.dump(path)
    assert path.read_text(encoding="utf-8") == text


def test_entry_without_lun_files_writes_no_key() -> None:
    assert "lun_files" not in _entry().to_json()
    data = _entry(lun_files=(_lun(),)).to_json()
    assert data["lun_files"] == [{"image": "luns.s10.xz", "size_bytes": 1024, "sha256_raw": "c" * 64,
                                  "sha256_scrubbed": "d" * 64}]


def test_verify_entry_checks_every_lun_file(tmp_path: Path) -> None:
    import hashlib

    data = bytes(4) + b"abcd" + bytes(4) + b"efgh"
    (tmp_path / "leer.dhd.xz").write_bytes(pack_xz(data))
    zeros = bytes(4096)
    (tmp_path / "leer.s10.xz").write_bytes(pack_xz(zeros))
    good = _lun("leer.s10.xz", size_bytes=4096, sha256_scrubbed=hashlib.sha256(zeros).hexdigest())
    entry = _entry(sha256_scrubbed=hashlib.sha256(data).hexdigest(), lun_files=(good,))
    assert verify_entry(tmp_path, entry) == data

    with pytest.raises(ManifestError, match="leer.s10.xz: SHA-256"):
        verify_entry(tmp_path, _entry(sha256_scrubbed=entry.sha256_scrubbed, lun_files=(_lun("leer.s10.xz"),)))
    with pytest.raises(ManifestError, match="leer.s10.xz: Größe"):
        verify_entry(tmp_path, _entry(sha256_scrubbed=entry.sha256_scrubbed,
                                      lun_files=(_lun("leer.s10.xz", size_bytes=1024,
                                                      sha256_scrubbed=good.sha256_scrubbed),)))
    dirty = zeros[:100] + b"x" + zeros[101:]
    (tmp_path / "leer.s11.xz").write_bytes(pack_xz(dirty))
    bad = _lun("leer.s11.xz", size_bytes=4096, sha256_scrubbed=hashlib.sha256(dirty).hexdigest())
    with pytest.raises(ManifestError, match="leer.s11.xz: nicht vollständig genullt"):
        verify_entry(tmp_path, _entry(sha256_scrubbed=entry.sha256_scrubbed, lun_files=(bad,)))


# --- Spec 024: expected values with drives ---------------------------------------

LUN_LISTING = (C64Partition(0, "SYSTEM", "SYS"), C64Partition(1, "D41", "41"), C64Partition(3, "WORK", "NAT"))
LUN_DRIVES = ({"id": 1, "lun": 0, "size": "3 MiB"}, {"id": 0, "lun": 1, "size": "2 MiB"},
              {"id": 6, "lun": 7, "size": "1 MiB", "in_table": False})


def test_expected_json_lists_drives_from_the_c64_and_the_scenario() -> None:
    scenario = scenario_from_dict(_drives(*LUN_DRIVES), "x")
    data = build_expected(scenario, "73", LUN_LISTING, ((0, 0), (1, 0), (0, 1)))
    assert data["c64"]["drives"] == [[0, 0], [1, 0], [0, 1]]
    assert data["scenario_values"]["drives"] == [
        {"id": 1, "lun": 0, "size_bytes": 3 * MIB, "in_table": True},
        {"id": 0, "lun": 1, "size_bytes": 2 * MIB, "in_table": True},
        {"id": 6, "lun": 7, "size_bytes": 1 * MIB, "in_table": False},
    ]
    assert data["deviations"] == []


def test_expected_json_has_drives_only_with_drives() -> None:
    data = build_expected(scenario_from_dict(_scenario(), "x"), "73", LUN_LISTING)
    assert "drives" not in data["c64"] and "drives" not in data["scenario_values"]


def test_other_drive_order_is_a_deviation() -> None:
    scenario = scenario_from_dict(_drives(*LUN_DRIVES), "x")
    data = build_expected(scenario, "73", LUN_LISTING, ((0, 0), (0, 1), (1, 0)))
    assert data["c64"]["drives"] == [[0, 0], [0, 1], [1, 0]]
    assert data["deviations"] == [
        "Laufwerkstabelle: ID/LUN 0/0, 0/1, 1/0 statt 0/0, 1/0, 0/1 laut Szenario"]


# --- Spec 024: add drive ----------------------------------------------------------

def _drive_table_lines(entries) -> list[str]:
    """Table as „add drive“ v2.00 draws it (lines 1250–1400, preliminary test T001)."""
    lines = ["CURRENTLY RECOGNIZED SCSI DRIVES", "", " DEV LUN   DEV LUN   DEV LUN   DEV LUN",
             " ... ...   ... ...   ... ...   ... ..."]
    for row in range(14):
        cells = []
        for column in range(4):
            index = column * 14 + row
            cells.append(f"  {entries[index][0]}   {entries[index][1]}" if index < len(entries) else "  -   -")
        lines.append("".join(cell.ljust(10) for cell in cells).rstrip())
    return lines


# Screen from the preliminary test (T001) after adding ID 0/LUN 1
ADD01_TABLE = _drive_table_lines([(0, 0), (1, 0), (0, 1)]) + [
    "", "SCANNING FOR NEW SCSI DRIVE:   DEV LUN", "                               ... ...",
    "DRIVE FOUND:  2.1 MB            0   1", "WRITING HARDWARE BLOCK", "READY.", ""]


def _screen(lines):
    from tools.vice_testdata.screen import Screen

    return Screen(tuple(lines), tuple("" for _ in lines))


def test_drive_table_lines_match_the_screen_from_the_spike() -> None:
    assert ADD01_TABLE[4:7] == ["  0   0     -   -     -   -     -   -", "  1   0     -   -     -   -     -   -",
                                "  0   1     -   -     -   -     -   -"]
    assert ADD01_TABLE[7] == "  -   -     -   -     -   -     -   -"


def test_parse_drive_table_with_three_drives() -> None:
    from tools.vice_testdata.hdtools import parse_drive_table

    assert parse_drive_table(_screen(ADD01_TABLE)) == ((0, 0), (1, 0), (0, 1))


def test_parse_drive_table_with_55_drives_in_all_columns() -> None:
    from tools.vice_testdata.hdtools import parse_drive_table

    entries = [(0, 0)] + [(i, l) for i in range(6, -1, -1) for l in range(7, -1, -1) if (i, l) != (0, 0)][:54]
    screen = _screen(_drive_table_lines(entries) + ["", "READY."])
    assert screen.lines[17].endswith("-   -")  # Slot 55 stays the end marker
    assert parse_drive_table(screen) == tuple(entries)


def test_parse_drive_table_without_table_is_an_error() -> None:
    from tools.vice_testdata.hdtools import HdToolsError, parse_drive_table

    with pytest.raises(HdToolsError, match="Tabelle"):
        parse_drive_table(_screen(["READY."]))


class _AddDriveSession:
    """Stand-in session for „add drive“ v2.00, based on the screens from the preliminary test (T001)."""

    def __init__(self, table, found, size_text="3.15", outcome="found") -> None:
        self.table = list(table)
        self.found = found
        self.size_text = size_text
        self.outcome = outcome
        self.state = "ready"
        self.typed: list[str] = []

    def _lines(self) -> list[str]:
        if self.state == "ready":
            return ["READY."]
        if self.state == "intro":
            return ["            ADD DRIVE V2.00", "", "   BEFORE CONTINUING YOU SHOULD PLACE",
                    "    YOUR HD INTO CONFIGURATION MODE.", "", "      PRESS RETURN TO CONTINUE..."]
        if self.state == "ask":
            return ["", "ADD OR REMOVE DRIVE (A/R)?"]
        if self.state == "nodevice":
            return ["      PRESS RETURN TO CONTINUE...", "", "?DEVICE NOT PRESENT  ERROR IN 1120", "READY."]
        scan = ["", "SCANNING FOR NEW SCSI DRIVE:   DEV LUN", "                               ... ..."]
        if self.state == "found":
            if self.outcome == "none":
                return _drive_table_lines(self.table) + scan + ["NO NEW DRIVES FOUND", "READY."]
            found = f"DRIVE FOUND:  {self.size_text} MB".ljust(32) + f"{self.found[0]}   {self.found[1]}"
            return _drive_table_lines(self.table) + scan + [found, "ADD DRIVE TO SYSTEM (Y/N)?"]
        if self.state == "written":
            found = f"DRIVE FOUND:  {self.size_text} MB".ljust(32) + f"{self.found[0]}   {self.found[1]}"
            return _drive_table_lines(self.table) + scan + [found, "WRITING HARDWARE BLOCK", "READY."]
        return ["READY."]

    def screen(self):
        return _screen(self._lines())

    def type(self, keys: str) -> None:
        self.typed.append(keys)
        if keys == "RUN\r":
            self.state = "intro"
        elif self.state == "intro" and keys == "\r":
            self.state = "nodevice" if self.outcome == "nodevice" else "ask"
        elif self.state == "ask" and keys == "A\r":
            self.state = "found"
        elif self.state == "found" and keys == "Y\r":
            self.table.append(self.found)
            self.state = "written"
        elif self.state == "found" and keys == "N\r":
            self.state = "aborted"

    def wait(self, predicate, what, timeout=30.0):
        from tools.vice_testdata.screen import ScreenTimeout

        screen = self.screen()
        if not predicate(screen):
            raise ScreenTimeout(what, screen.text, timeout)
        return screen

    def wait_text(self, text, timeout=30.0):
        return self.wait(lambda s: text in s, text, timeout)

    def wait_ready(self, timeout=30.0):
        return self.wait_text("READY.", timeout)


def test_add_drive_answers_the_questions_and_returns_the_table(monkeypatch) -> None:
    from tools.vice_testdata import hdtools
    from tools.vice_testdata.scenario import ScenarioDrive

    loaded = []
    monkeypatch.setattr(hdtools, "_load_program", lambda session, name, device, timeout=60.0: loaded.append(
        (name, device)))
    session = _AddDriveSession([(0, 0)], (1, 0))
    table = hdtools.add_drive(session, ScenarioDrive(1, 0, 3 * MIB))
    assert loaded == [("ADD DRIVE", hdtools.SYSTEM_DEVICE)]
    assert session.typed == ["RUN\r", "\r", "A\r", "Y\r"]
    assert table == ((0, 0), (1, 0))


def test_add_drive_refuses_another_drive(monkeypatch) -> None:
    from tools.vice_testdata import hdtools
    from tools.vice_testdata.scenario import ScenarioDrive

    monkeypatch.setattr(hdtools, "_load_program", lambda *args, **kwargs: None)
    session = _AddDriveSession([(0, 0)], (0, 1), size_text="2.1")
    with pytest.raises(hdtools.HdToolsError, match="ID 0/LUN 1 statt ID 1/LUN 0"):
        hdtools.add_drive(session, ScenarioDrive(1, 0, 3 * MIB))
    assert session.typed[-1] == "N\r" and session.table == [(0, 0)]


def test_add_drive_refuses_another_size(monkeypatch) -> None:
    from tools.vice_testdata import hdtools
    from tools.vice_testdata.scenario import ScenarioDrive

    monkeypatch.setattr(hdtools, "_load_program", lambda *args, **kwargs: None)
    session = _AddDriveSession([(0, 0)], (1, 0), size_text="2.1")
    with pytest.raises(hdtools.HdToolsError, match="2.1 MB statt 3.15 MB"):
        hdtools.add_drive(session, ScenarioDrive(1, 0, 3 * MIB))
    assert session.typed[-1] == "N\r"


def test_add_drive_without_new_drive_is_an_error(monkeypatch) -> None:
    from tools.vice_testdata import hdtools
    from tools.vice_testdata.scenario import ScenarioDrive

    monkeypatch.setattr(hdtools, "_load_program", lambda *args, **kwargs: None)
    session = _AddDriveSession([(0, 0), (1, 0)], None, outcome="none")
    with pytest.raises(hdtools.HdToolsError, match="NO NEW DRIVES FOUND"):
        hdtools.add_drive(session, ScenarioDrive(0, 1, 2 * MIB))


@pytest.mark.parametrize("blocks, text", [(6144, "3.15"), (4096, "2.1"), (2048, "1.05"), (114688, "58.72")])
def test_add_drive_size_text_like_basic(blocks, text) -> None:
    from tools.vice_testdata.hdtools import add_drive_size_text

    assert add_drive_size_text(blocks * 512) == text


def _drive_set(tmp_path: Path, drives):
    from tools.vice_testdata.build import lun_path

    scenario = scenario_from_dict(_drives(*drives, image_size="4 MiB"), "luns")
    raw = tmp_path / "raw" / "luns.dhd"
    side = tmp_path / "side"
    raw.parent.mkdir()
    side.mkdir()
    data = bytearray(4 * MIB)
    data[384 * 512 + 0x500:384 * 512 + 0x500 + 56] = bytes([0x00]) + bytes([0xFF] * 55)
    raw.write_bytes(bytes(data))
    for drive in scenario.drives:
        (side / lun_path(raw, drive).name).write_bytes(b"")
    return scenario, raw, side


def test_add_drives_lays_out_one_file_per_pass_in_scenario_order(tmp_path: Path, monkeypatch) -> None:
    import contextlib

    from tools.vice_testdata import build, hdtools

    scenario, raw, side = _drive_set(tmp_path, LUN_DRIVES)
    seen, table = [], [(0, 0)]

    def fake_add_drive(session, drive):
        seen.append(sorted(p.name for p in raw.parent.iterdir()))
        table.append((drive.scsi_id, drive.lun))
        return tuple(table)

    monkeypatch.setattr(hdtools, "add_drive", fake_add_drive)
    result, restarts = build.add_drives(scenario, raw, side, lambda: contextlib.nullcontext(None), lambda _: None)
    assert seen == [["luns.dhd", "luns.s10"], ["luns.dhd", "luns.s01", "luns.s10"]]
    assert result == ((0, 0), (1, 0), (0, 1)) and restarts == 0
    assert sorted(p.name for p in raw.parent.iterdir()) == ["luns.dhd", "luns.s01", "luns.s10", "luns.s67"]


def test_add_drives_restarts_after_a_hang_without_adding_twice(tmp_path: Path, monkeypatch) -> None:
    import contextlib

    from tools.vice_testdata import build, hdtools
    from tools.vice_testdata.screen import ScreenTimeout

    scenario, raw, side = _drive_set(tmp_path, LUN_DRIVES[:2])
    calls = []

    def fake_add_drive(session, drive):
        calls.append((drive.scsi_id, drive.lun))
        if len(calls) == 1:
            raise ScreenTimeout("Suche nach dem neuen Laufwerk", "", 180)
        if len(calls) == 3:
            # Hang after writing: the table in the file already contains the drive.
            data = bytearray(raw.read_bytes())
            data[384 * 512 + 0x500:384 * 512 + 0x503] = bytes([0x00, 0x10, 0x01])
            raw.write_bytes(bytes(data))
            raise ScreenTimeout("Ende von add drive", "", 180)
        return ((0, 0), (1, 0))

    monkeypatch.setattr(hdtools, "add_drive", fake_add_drive)
    lines, hangs = [], []
    result, restarts = build.add_drives(scenario, raw, side, lambda: contextlib.nullcontext(None), lines.append,
                                        lambda session, error, number: hangs.append((error.what, number)))
    assert calls == [(1, 0), (1, 0), (0, 1)]
    assert result == ((0, 0), (1, 0), (0, 1)) and restarts == 2
    assert hangs == [("Suche nach dem neuen Laufwerk", 1), ("Ende von add drive", 2)]
    assert any("steht aber schon in der Tabelle" in line for line in lines)


def test_add_drives_limits_restarts_per_drive(tmp_path: Path, monkeypatch) -> None:
    import contextlib

    from tools.vice_testdata import build, hdtools
    from tools.vice_testdata.screen import ScreenTimeout

    scenario, raw, side = _drive_set(tmp_path, LUN_DRIVES[:2])

    def always_hangs(session, drive):
        raise ScreenTimeout("Frage add/remove", "", 20)

    monkeypatch.setattr(hdtools, "add_drive", always_hangs)
    with pytest.raises(ScreenTimeout):
        build.add_drives(scenario, raw, side, lambda: contextlib.nullcontext(None), lambda _: None)


def test_add_drives_stops_when_the_table_differs(tmp_path: Path, monkeypatch) -> None:
    import contextlib

    from tools.vice_testdata import build, hdtools

    scenario, raw, side = _drive_set(tmp_path, LUN_DRIVES[:2])
    monkeypatch.setattr(hdtools, "add_drive", lambda session, drive: ((0, 0), (0, 1)))
    with pytest.raises(build.BuildError, match="nichts abgelegt"):
        build.add_drives(scenario, raw, side, lambda: contextlib.nullcontext(None), lambda _: None)


def test_duration_and_size_text() -> None:
    from tools.vice_testdata.build import duration_text, size_text

    assert duration_text(12.84) == "12.8 s" and duration_text(700) == "11 min 40 s"
    assert size_text(3 * MIB) == "3 MiB" and size_text(3072) == "3 KiB" and size_text(1536) == "1536 B" and size_text(1000) == "1000 B"


# --- Spec 024: delete bug across drive boundaries (delete_fails) -----------------

FAILING_STEPS = (_create(1, "KLEIN", "native", blocks=256), _create(2, "GRENZE", "native", blocks=16384),
                 _create(3, "D81", "1581"), _delete(1))


def test_delete_fails_keeps_the_partitions_from_before_the_delete() -> None:
    scenario = scenario_from_dict(_steps_scenario(*FAILING_STEPS, delete_fails=True), "x")
    assert scenario.delete_fails
    assert [p.number for p in scenario.partitions] == [1, 2, 3]
    assert scenario.deleted == ()
    assert [s.action for s in scenario.steps] == ["create", "create", "create", "delete"]
    assert not scenario_from_dict(_steps_scenario(*FAILING_STEPS), "x").delete_fails


@pytest.mark.parametrize("data, field, reason", [
    (_steps_scenario(*FAILING_STEPS, delete_fails="ja"), "delete_fails", "true oder false erwartet"),
    (_scenario(delete_fails=True), "delete_fails", "braucht [[step]]"),
    (_steps_scenario(*FAILING_STEPS[:3], delete_fails=True), "delete_fails", "mindestens einen Löschschritt"),
    (_steps_scenario(*FAILING_STEPS, _create(4, "NEU", "1541"), delete_fails=True), "delete_fails",
     "Löschschritte nur am Ende"),
])
def test_invalid_delete_fails(data, field, reason) -> None:
    with pytest.raises(ScenarioError) as error:
        scenario_from_dict(data, "test", "test.toml")
    assert (error.value.source, error.value.field) == ("test.toml", field)
    assert reason in error.value.reason


def test_expected_json_has_delete_fails_only_if_set() -> None:
    listing = (C64Partition(0, "SYSTEM", "SYS"), C64Partition(1, "KLEIN", "NAT"), C64Partition(2, "GRENZE", "NAT"),
               C64Partition(3, "D81", "81"))
    data = build_expected(scenario_from_dict(_steps_scenario(*FAILING_STEPS, delete_fails=True), "x"), "73", listing)
    assert data["scenario_values"]["delete_fails"] is True
    assert data["scenario_values"]["deleted"] == [] and data["deviations"] == []
    other = build_expected(scenario_from_dict(_steps_scenario(*GELOESCHT_STEPS), "x"), "73", listing)
    assert "delete_fails" not in other["scenario_values"]


# --- Spec 024: drives before and after the partition steps -----------------------

def test_drives_before_steps() -> None:
    scenario = scenario_from_dict(_drives(*LUN_DRIVES, drives_before_steps=1), "x")
    assert scenario.drives_before_steps == 1 and scenario.drives_before_count == 1
    assert [d.file_suffix for d in scenario.table_drives] == ["s10", "s01"]
    default = scenario_from_dict(_drives(*LUN_DRIVES), "x")
    assert default.drives_before_steps is None and default.drives_before_count == 2


@pytest.mark.parametrize("data, reason", [
    (_scenario(drives_before_steps=0), "braucht [[drive]]"),
    (_drives(*LUN_DRIVES, drives_before_steps=3), "liegt nicht in 0–2"),
    (_drives(*LUN_DRIVES, drives_before_steps=-1), "liegt nicht in 0–2"),
    (_drives(*LUN_DRIVES, drives_before_steps=True), "liegt nicht in 0–2"),
])
def test_invalid_drives_before_steps(data, reason) -> None:
    with pytest.raises(ScenarioError) as error:
        scenario_from_dict(data, "test", "test.toml")
    assert error.value.field == "drives_before_steps" and reason in error.value.reason


def test_expected_json_has_drives_before_steps_only_if_set() -> None:
    table = ((0, 0), (1, 0), (0, 1))
    with_key = build_expected(scenario_from_dict(_drives(*LUN_DRIVES, drives_before_steps=1), "x"), "73",
                              LUN_LISTING, table)
    assert with_key["scenario_values"]["drives_before_steps"] == 1
    without = build_expected(scenario_from_dict(_drives(*LUN_DRIVES), "x"), "73", LUN_LISTING, table)
    assert "drives_before_steps" not in without["scenario_values"]


def test_add_drives_in_two_parts(tmp_path: Path, monkeypatch) -> None:
    """drives_before_steps: first a part, later the rest; .s67 only at the very end."""
    import contextlib

    from tools.vice_testdata import build, hdtools

    scenario, raw, side = _drive_set(tmp_path, LUN_DRIVES)
    table = [(0, 0)]

    def fake_add_drive(session, drive):
        table.append((drive.scsi_id, drive.lun))
        return tuple(table)

    monkeypatch.setattr(hdtools, "add_drive", fake_add_drive)
    open_config = lambda: contextlib.nullcontext(None)  # noqa: E731
    first, _ = build.add_drives(scenario, raw, side, open_config, lambda _: None, start=0, stop=1)
    assert first == ((0, 0), (1, 0))
    assert sorted(p.name for p in raw.parent.iterdir()) == ["luns.dhd", "luns.s10"]
    rest, _ = build.add_drives(scenario, raw, side, open_config, lambda _: None, start=1)
    assert rest == ((0, 0), (1, 0), (0, 1))
    assert sorted(p.name for p in raw.parent.iterdir()) == ["luns.dhd", "luns.s01", "luns.s10", "luns.s67"]


# --- hang in viele_luns: missed click on the drive status (16.12.2026) ---

def test_add_drive_without_config_mode_fails_at_once(monkeypatch) -> None:
    """Without configuration mode add drive ends with ?DEVICE NOT PRESENT; do not wait 20 s."""
    from tools.vice_testdata import hdtools
    from tools.vice_testdata.scenario import ScenarioDrive

    monkeypatch.setattr(hdtools, "_load_program", lambda *args, **kwargs: None)
    session = _AddDriveSession([(0, 0)], (1, 0), outcome="nodevice")
    with pytest.raises(hdtools.ConfigModeError, match="Gerät 30 antwortet nicht"):
        hdtools.add_drive(session, ScenarioDrive(1, 0, 3 * MIB))
    assert session.typed == ["RUN\r", "\r"]


def test_add_drives_restarts_when_the_config_mode_is_missing(tmp_path: Path, monkeypatch) -> None:
    import contextlib

    from tools.vice_testdata import build, hdtools

    scenario, raw, side = _drive_set(tmp_path, LUN_DRIVES[:1])
    calls = []

    def fake_add_drive(session, drive):
        calls.append((drive.scsi_id, drive.lun))
        if len(calls) == 1:
            raise hdtools.ConfigModeError("add drive: Gerät 30 antwortet nicht, Konfigurationsmodus nicht gesetzt")
        return ((0, 0), (1, 0))

    monkeypatch.setattr(hdtools, "add_drive", fake_add_drive)
    lines, hangs = [], []
    result, restarts = build.add_drives(scenario, raw, side, lambda: contextlib.nullcontext(None), lines.append,
                                        lambda session, error, number: hangs.append((type(error).__name__, number)))
    assert calls == [(1, 0), (1, 0)]
    assert result == ((0, 0), (1, 0)) and restarts == 1
    assert hangs == [("ConfigModeError", 1)]
    assert any("Konfigurationsmodus nicht gesetzt; VICE wird neu gestartet (1/" in line for line in lines)


class _ClickSession:
    def wait_ready(self, timeout=30.0):
        return None

    def settle(self, seconds=0.3):
        return None


class _ClickXServer:
    """The menu only opens after ``opens_after`` clicks on the drive status (None: never)."""

    def __init__(self, settings, opens_after) -> None:
        self.settings = settings
        self.opens_after = opens_after
        self.clicks: list[str] = []
        self.shots: list[str] = []

    def click(self, x, y, button=1):
        self.clicks.append("led" if (x, y) == self.settings.click_drive_led else "item")

    def light_fraction(self, x, y, radius=4):
        assert (x, y) == self.settings.click_config_item
        led = self.clicks.count("led")
        return 1.0 if self.opens_after is not None and led >= self.opens_after else 0.0

    def screenshot(self, path):
        self.shots.append(Path(path).name)


@pytest.mark.parametrize("opens_after, clicks, repeated", [
    (1, ["led", "item"], 0),
    (2, ["led", "led", "item"], 1),
    (None, ["led", "led", "led", "item"], 2),
])
def test_click_config_mode_repeats_the_click_until_the_menu_is_open(
        tmp_path: Path, monkeypatch, opens_after, clicks, repeated) -> None:
    from types import SimpleNamespace

    from tools.vice_testdata import hdtools

    monkeypatch.setattr(hdtools, "MENU_OPEN_WAIT", 0.0)
    settings = SimpleNamespace(click_drive_led=(327, 643), click_config_item=(185, 535))
    xserver = _ClickXServer(settings, opens_after)
    assert hdtools.click_config_mode(_ClickSession(), xserver, settings, tmp_path) == repeated
    assert xserver.clicks == clicks
    assert xserver.shots == ["config-1-vorher.png", "config-2-menue.png", "config-3-nachher.png"]


# --- Spec 026: several installations ([[install]]) ------------------------------

def _install(start: int, *partitions: dict, **extra) -> dict:
    data = {"start_block": start, **extra}
    if partitions:
        data["partition"] = list(partitions)
    return data


ALT = {"number": 1, "name": "ALT", "type": "native", "blocks": 256}
NEU = {"number": 1, "name": "NEU", "type": "native", "blocks": 512}


def _installs(mode: str = "compose", first: dict | None = None, second: dict | None = None, **changes) -> dict:
    data = {
        "description": "Test",
        "image_size": "32 MiB",
        "install_mode": mode,
        "install": [first or _install(384, ALT), second or _install(4096, NEU)],
    }
    data.update(changes)
    return data


def test_compose_scenario_shows_the_partitions_of_the_lower_installation() -> None:
    scenario = scenario_from_dict(_installs(), "altes_system")
    assert scenario.install_mode == "compose"
    assert [i.start_block for i in scenario.installs] == [384, 4096]
    assert scenario.installs[0].partitions == (ScenarioPartition(1, "ALT", "native", 256),)
    assert scenario.installs[1].partitions == (ScenarioPartition(1, "NEU", "native", 512),)
    assert all(i.clear_below and i.expect_error is None for i in scenario.installs)
    assert scenario.partitions == scenario.installs[0].partitions
    assert scenario.install_start_block == 384
    assert scenario.start_block is None and scenario.steps == ()


def test_reinstall_with_expected_error_shows_no_partitions() -> None:
    second = _install(4096, clear_below=False, expect_error="WRITE ERROR 4")
    scenario = scenario_from_dict(_installs("reinstall", second=second), "neuinstallation_abgebrochen")
    assert scenario.install_mode == "reinstall"
    assert scenario.installs[1].clear_below is False
    assert scenario.installs[1].expect_error == "WRITE ERROR 4"
    assert scenario.installs[1].steps == ()
    assert scenario.partitions == ()


def test_reinstall_without_error_shows_the_partitions_of_the_new_installation() -> None:
    scenario = scenario_from_dict(_installs("reinstall"), "x")
    assert scenario.partitions == scenario.installs[1].partitions


def test_installation_steps_are_played() -> None:
    first = {"start_block": 384, "step": [
        {"action": "create", "number": 1, "name": "A", "type": "1541"},
        {"action": "create", "number": 2, "name": "B", "type": "1541"},
        {"action": "delete", "number": 1},
    ]}
    scenario = scenario_from_dict(_installs(first=first), "x")
    install = scenario.installs[0]
    assert install.uses_steps
    assert [p.name for p in install.partitions] == ["B"]
    assert [(d.number, d.name) for d in install.deleted] == [(1, "A")]


def test_scenario_without_installations_has_none() -> None:
    scenario = scenario_from_dict(_scenario(), "x")
    assert scenario.installs == () and scenario.install_mode is None


@pytest.mark.parametrize("changes, field, reason", [
    ({"start_block": 384}, "install", "nicht zusammen mit start_block"),
    ({"partition": [ALT]}, "install", "nicht zusammen mit partition"),
    ({"step": []}, "install", "nicht zusammen mit step"),
    ({"drive": [{"id": 0, "lun": 1, "size": "2 MiB"}]}, "install", "nicht zusammen mit drive"),
    ({"install": [_install(384, ALT)]}, "install", "genau 2"),
    ({"install": [_install(384), _install(4096), _install(8192)]}, "install", "genau 2"),
    ({"install": "x"}, "install", "Liste"),
    ({"install_mode": "neu"}, "install_mode", "compose oder reinstall"),
    ({"install_mode": None}, "install_mode", "fehlt"),
    ({"install": [_install(4096, ALT), _install(384, NEU)]}, "install[1].start_block", "über"),
    ({"install": [_install(384, ALT), _install(384, NEU)]}, "install[1].start_block", "über"),
    ({"install": [_install(384, ALT), _install(4000, NEU)]}, "install[1].start_block", "Vielfaches"),
    ({"install": [_install(384, ALT), _install(32640, NEU)], "image_size": "16 MiB"},
     "install[1].start_block", "keine 2048"),
    ({"install": [{"partition": [ALT]}, _install(4096, NEU)]}, "install[0].start_block", "fehlt"),
    ({"install": [_install(384, ALT, clear_below=False), _install(4096, NEU)]},
     "install[0].clear_below", "nur bei der zweiten"),
    ({"install": [_install(384, ALT), _install(4096, NEU, clear_below=False)]},
     "install[1].clear_below", "nur bei reinstall"),
    ({"install": [_install(384, ALT), _install(4096, expect_error="WRITE ERROR 4")]},
     "install[1].expect_error", "nur bei reinstall"),
    ({"install": [_install(384, ALT), _install(4096, NEU, foo=1)]}, "install[1]", "unbekannte"),
    ({"install": [_install(384, {"number": 1, "name": "X", "type": "1601"}), _install(4096)]},
     "install[0].partition[0].type", "unbekannt"),
])
def test_invalid_installations_name_file_field_and_reason(changes, field, reason) -> None:
    with pytest.raises(ScenarioError) as error:
        scenario_from_dict(_installs(**changes), "test", "test.toml")
    assert (error.value.source, error.value.field) == ("test.toml", field)
    assert reason in error.value.reason


@pytest.mark.parametrize("second, field, reason", [
    (_install(4096, NEU, expect_error="WRITE ERROR 4"), "install[1].expect_error", "ohne Partitionen"),
    (_install(4096, expect_error=""), "install[1].expect_error", "nicht leer"),
    (_install(4096, NEU, clear_below="nein"), "install[1].clear_below", "true oder false"),
])
def test_invalid_reinstall_options(second, field, reason) -> None:
    with pytest.raises(ScenarioError) as error:
        scenario_from_dict(_installs("reinstall", second=second), "test", "test.toml")
    assert (error.value.field, reason in error.value.reason) == (field, True)


def test_clear_below_false_needs_a_start_block_above_zero() -> None:
    data = _installs("reinstall", first=_install(0, ALT), second=_install(4096, NEU, clear_below=False))
    assert scenario_from_dict(data, "x").installs[1].clear_below is False
    data["install"][0]["start_block"] = 0
    data["install"][1]["start_block"] = 0
    with pytest.raises(ScenarioError) as error:
        scenario_from_dict(data, "x", "x.toml")
    assert error.value.field == "install[1].start_block"


def test_install_mode_without_installations_is_an_error() -> None:
    with pytest.raises(ScenarioError) as error:
        scenario_from_dict(_scenario(install_mode="compose"), "x", "x.toml")
    assert error.value.field == "install_mode"


# --- Spec 026: installation mode and create sys with N --------------------------

class _CreateSysErrorSession(_CreateSysSession):
    """``create sys`` aborting in ``rewrite dos`` after the clear area (research R3)."""

    def __init__(self, total_blocks: int, ending: str) -> None:
        super().__init__(total_blocks)
        self.ending = ending

    def _lines(self) -> tuple[str, ...]:
        if self.state == "done":
            if self.ending == "error":
                return ("WRITING SYSTEM HEADER", "WRITE ERROR 4", "READY.")
            if self.ending == "other":
                return ("WRITING SYSTEM HEADER", "WRITE ERROR 2", "READY.")
        return super()._lines()


def test_install_dos_answers_n_when_the_area_below_is_kept(monkeypatch) -> None:
    from tools.vice_testdata import hdtools

    monkeypatch.setattr(hdtools, "_load_program", lambda *args, **kwargs: None)
    session = _CreateSysSession(65536)
    hdtools.install_dos(session, 4096, clear_below=False)
    assert session.typed[-1] == "N" and session.state == "done"


def test_install_dos_accepts_the_expected_error(monkeypatch) -> None:
    from tools.vice_testdata import hdtools

    monkeypatch.setattr(hdtools, "_load_program", lambda *args, **kwargs: None)
    session = _CreateSysErrorSession(65536, "error")
    screen = hdtools.install_dos(session, 4096, clear_below=False, expect_error="WRITE ERROR 4")
    assert "WRITE ERROR 4" in screen


@pytest.mark.parametrize("ending, expect_error, message", [
    ("success", "WRITE ERROR 4", "statt des erwarteten"),
    ("other", "WRITE ERROR 4", "WRITE ERROR 2"),
    ("error", None, "WRITE ERROR 4"),
])
def test_install_dos_rejects_an_unexpected_ending(monkeypatch, ending, expect_error, message) -> None:
    from tools.vice_testdata import hdtools

    monkeypatch.setattr(hdtools, "_load_program", lambda *args, **kwargs: None)
    session = _CreateSysErrorSession(65536, ending)
    with pytest.raises(hdtools.HdToolsError) as error:
        hdtools.install_dos(session, 4096, clear_below=False, expect_error=expect_error)
    assert message in str(error.value)


class _MenuXServer:
    def __init__(self, opens_after: int) -> None:
        self.opens_after = opens_after
        self.clicks: list[tuple[int, int]] = []

    def screenshot(self, path):
        return path

    def click(self, x: int, y: int, button: int = 1) -> None:
        self.clicks.append((x, y))

    def light_fraction(self, x: int, y: int, radius: int = 4) -> float:
        return 1.0 if len(self.clicks) >= self.opens_after else 0.0


class _ReadySession:
    def wait_ready(self, timeout: float = 30.0):
        return None

    def settle(self, seconds: float = 0.3) -> None:
        pass


def test_click_install_mode_uses_its_own_menu_item(monkeypatch, tmp_path: Path) -> None:
    from tools.vice_testdata import hdtools

    monkeypatch.setattr(hdtools, "MENU_OPEN_WAIT", 0.0)
    settings = settings_from_dict({"click": {"install_item": [190, 570]}}, env={})
    xserver = _MenuXServer(opens_after=2)
    repeated = hdtools.click_install_mode(_ReadySession(), xserver, settings, tmp_path)
    assert repeated == 1
    assert xserver.clicks == [settings.click_drive_led, settings.click_drive_led, (190, 570)]


def test_install_item_default_and_environment() -> None:
    assert settings_from_dict({}, env={}).click_install_item == (185, 562)
    env = {"CMDPS_VICE_CLICK_INSTALL_ITEM": "200,580"}
    assert settings_from_dict({}, env=env).click_install_item == (200, 580)


# --- Spec 026: composing -----------------------------------------------------------

def test_compose_takes_the_lower_part_from_the_first_image(tmp_path: Path) -> None:
    from tools.vice_testdata.build import compose_images

    lower = build_dhd(tmp_path / "unten.dhd", 1024, partitions=[system(144), (0x01, "ALT", 144, 256)],
                      drive_map=[(0, 0, 0)], table_end=1024)
    upper = tmp_path / "oben.dhd"
    upper.write_bytes(bytes([0xAB]) * (1024 * 512))
    target = tmp_path / "ziel.dhd"

    compose_images(lower, upper, 512, target)

    data = target.read_bytes()
    assert data[:512 * 512] == lower.read_bytes()[:512 * 512]
    assert data[512 * 512:] == bytes([0xAB]) * (512 * 512)


def test_compose_refuses_partitions_reaching_the_upper_system(tmp_path: Path) -> None:
    from tools.vice_testdata.build import BuildError, compose_images

    lower = build_dhd(tmp_path / "unten.dhd", 1024, partitions=[system(144), (0x01, "ALT", 144, 512)],
                      drive_map=[(0, 0, 0)], table_end=1024)
    upper = tmp_path / "oben.dhd"
    upper.write_bytes(bytes(1024 * 512))
    with pytest.raises(BuildError) as error:
        compose_images(lower, upper, 512, tmp_path / "ziel.dhd")
    assert "ALT" in str(error.value) and "656" in str(error.value) and "512" in str(error.value)


# --- Spec 026: scrubbing several systems ------------------------------------------

from tools.vice_testdata.scrub import keep_list  # noqa: E402


def _two_systems(tmp_path: Path, upper_table: bool = True) -> Path:
    """Lower system at 0, upper at 512 blocks; start blocks in the table are absolute."""
    lower = build_dhd(tmp_path / "zwei.dhd", 1024, partitions=[system(144), (0x01, "ALT", 144, 128)],
                      drive_map=[(0, 0, 0)], table_end=1024)
    upper = build_dhd(tmp_path / "oben.dhd", 512,
                      partitions=[(0xFF, "SYSTEM", 512, 144), (0x01, "NEU", 656, 64)],
                      drive_map=[(0, 0, 0)], table_end=1024)
    data = bytearray(lower.read_bytes())
    upper_data = bytearray(upper.read_bytes())
    if not upper_table:
        upper_data[0x5E6:0x5E8] = b"\x7f\x00"   # Table pointer into nowhere
    data[512 * 512:512 * 512 + len(upper_data)] = upper_data
    lower.write_bytes(data)
    return lower


def test_keep_list_keeps_the_structures_of_both_systems(tmp_path: Path) -> None:
    dhd = _two_systems(tmp_path)
    evaluation = evaluate(dhd)
    assert evaluation.further_x_blocks == (512,)
    keep = keep_list(evaluation, dhd.name, dhd)
    upper = 512 * 512
    assert any(k.start <= upper + 0x400 and k.end >= upper + 0x600 for k in keep)
    assert any(k.start >= upper + 0x600 and "Partitionstabelle" in k.what for k in keep)
    assert any(k.start < upper and "Partitionstabelle" in k.what for k in keep)


def test_keep_list_without_readable_upper_table_keeps_its_config_block(tmp_path: Path) -> None:
    dhd = _two_systems(tmp_path, upper_table=False)
    keep = keep_list(evaluate(dhd), dhd.name, dhd)
    upper = 512 * 512
    assert any(k.start <= upper + 0x400 and k.end >= upper + 0x600 for k in keep)
    assert not any(k.start >= upper + 0x600 for k in keep)


def test_scrub_zeroes_up_to_the_end_of_the_upper_system(tmp_path: Path) -> None:
    from tools.vice_testdata.scrub import scrub_generated

    dhd = _two_systems(tmp_path)
    data = bytearray(dhd.read_bytes())
    data[600 * 512] = 0x55                 # in the upper system (up to block 512 + 144)
    data[700 * 512] = 0x66                 # behind the upper system
    dhd.write_bytes(data)
    result = scrub_generated(dhd, tmp_path / "out" / "zwei.dhd")
    scrubbed = (tmp_path / "out" / "zwei.dhd").read_bytes()
    assert scrubbed[600 * 512] == 0 and scrubbed[700 * 512] == 0x66
    assert max(z.end for z in result.zero_ranges) == (512 + 144) * 512


def test_scrub_without_valid_system_partition_uses_144_blocks(tmp_path: Path) -> None:
    from tools.vice_testdata.scrub import scrub_generated

    dhd = build_dhd(tmp_path / "kaputt.dhd", 1024, partitions=[(0xFF, "SYSTEM", 512, 144)],
                    drive_map=[(0, 0, 0)], table_end=1024)
    data = bytearray(dhd.read_bytes())
    data[100 * 512] = 0x55
    data[200 * 512] = 0x66
    dhd.write_bytes(data)
    assert evaluate(dhd).system_partition_end is None
    result = scrub_generated(dhd, tmp_path / "out" / "kaputt.dhd")
    scrubbed = (tmp_path / "out" / "kaputt.dhd").read_bytes()
    assert scrubbed[100 * 512] == 0 and scrubbed[200 * 512] == 0x66
    assert max(z.end for z in result.zero_ranges) == 144 * 512


# --- Spec 026: expected values with installations --------------------------------

from tools.vice_testdata.expected import NO_RESPONSE  # noqa: E402

def test_expected_json_lists_installations() -> None:
    compose = scenario_from_dict(_installs(), "altes_system")
    listing = (C64Partition(0, "SYSTEM", "SYS"), C64Partition(1, "ALT", "NAT"))
    data = build_expected(compose, "73, CMD HD DOS V1.92, 00, 00", listing)
    assert data["scenario_values"]["install_mode"] == "compose"
    assert data["scenario_values"]["installs"] == [{"start_block": 384}, {"start_block": 4096}]
    assert data["deviations"] == []

    second = _install(4096, clear_below=False, expect_error="WRITE ERROR 4")
    reinstall = scenario_from_dict(_installs("reinstall", second=second), "x")
    data = build_expected(reinstall, NO_RESPONSE, ())
    assert data["scenario_values"]["installs"][1] == {
        "start_block": 4096, "clear_below": False, "expect_error": "WRITE ERROR 4"}
    assert data["c64"] == {"source": data["c64"]["source"], "drive_status": NO_RESPONSE, "partitions": []}
    assert data["deviations"] == []


def test_expected_json_without_installations_has_no_install_keys() -> None:
    data = build_expected(scenario_from_dict(_scenario(), "x"), "73, CMD HD DOS V1.92, 00, 00", ())
    assert "install_mode" not in data["scenario_values"] and "installs" not in data["scenario_values"]


# --- Spec 027: removing a drive ([[remove_drive]]) ----------------------------------

REMOVE_DRIVES = LUN_DRIVES[:2]  # ID 1/LUN 0, then ID 0/LUN 1 (like luns_grenze)


def _removing(*removals, drives=REMOVE_DRIVES, **changes):
    return _drives(*drives, remove_drive=list(removals), **changes)


def test_remove_drive_entries_in_file_order() -> None:
    """data-model.md ScenarioRemoval.scsi_id/lun, Scenario.removed_drives, final_drive_order."""
    scenario = scenario_from_dict(_removing({"id": 1, "lun": 0}), "x")
    assert [(r.scsi_id, r.lun) for r in scenario.removed_drives] == [(1, 0)]
    assert scenario.final_drive_order == ((0, 0), (0, 1))
    both = scenario_from_dict(_removing({"id": 0, "lun": 1}, {"id": 1, "lun": 0}), "x")
    assert [(r.scsi_id, r.lun) for r in both.removed_drives] == [(0, 1), (1, 0)]
    assert both.final_drive_order == ((0, 0),)


def test_scenario_without_removals_has_none() -> None:
    scenario = scenario_from_dict(_drives(*REMOVE_DRIVES), "x")
    assert scenario.removed_drives == ()
    assert scenario.final_drive_order == ((0, 0), (1, 0), (0, 1))


@pytest.mark.parametrize("data, field, reason", [
    (_scenario(remove_drive=[{"id": 1, "lun": 0}]), "remove_drive", "braucht [[drive]]"),
    (_removing({"id": 1, "lun": 0}, drives=()), "remove_drive", "braucht [[drive]]"),
    (_removing({"id": 1, "lun": 0, "datei": False}), "remove_drive[0]", "unbekannte Schlüssel"),
    (_removing({"id": 7, "lun": 0}), "remove_drive[0].id", "7 liegt nicht in 0–6"),
    (_removing({"id": "1", "lun": 0}), "remove_drive[0].id", "liegt nicht in 0–6"),
    (_removing({"id": 1, "lun": 8}), "remove_drive[0].lun", "8 liegt nicht in 0–7"),
    (_removing({"id": 1, "lun": True}), "remove_drive[0].lun", "liegt nicht in 0–7"),
    (_removing({"id": 0, "lun": 0}), "remove_drive[0]", "Systemlaufwerk"),
    (_removing({"id": 2, "lun": 0}), "remove_drive[0]", "ID 2/LUN 0 steht nicht in [[drive]]"),
    (_removing({"id": 6, "lun": 7}, drives=LUN_DRIVES), "remove_drive[0]", "in_table = false"),
    (_removing({"id": 1, "lun": 0}, {"id": 1, "lun": 0}), "remove_drive[1]", "ID 1/LUN 0 ist doppelt"),
    (_removing("s10"), "remove_drive[0]", "Tabelle erwartet"),
    (_drives(*REMOVE_DRIVES, remove_drive={"id": 1, "lun": 0}), "remove_drive", "Liste von [[remove_drive]]"),
])
def test_invalid_remove_drive_names_file_field_and_reason(data, field, reason) -> None:
    with pytest.raises(ScenarioError) as error:
        scenario_from_dict(data, "test", "test.toml")
    assert (error.value.source, error.value.field) == ("test.toml", field)
    assert reason in error.value.reason


def test_remove_drive_not_with_installations() -> None:
    data = {"description": "Test", "image_size": "32 MiB", "install_mode": "compose",
            "install": [{"start_block": 384}, {"start_block": 4096}], "remove_drive": [{"id": 1, "lun": 0}]}
    with pytest.raises(ScenarioError) as error:
        scenario_from_dict(data, "test", "test.toml")
    assert "remove_drive" in error.value.reason


@pytest.mark.skipif(sys.version_info < (3, 11), reason="Werkzeug benötigt Python ≥ 3.11")
def test_all_scenario_files_load_and_only_luns_entfernt_removes() -> None:
    from tools.vice_testdata.scenario import load_all

    scenarios = load_all()
    removing = {name: [(r.scsi_id, r.lun) for r in s.removed_drives] for name, s in scenarios.items()
                if s.removed_drives}
    assert removing == {"luns_entfernt": [(1, 0)]}
    assert scenarios["luns_entfernt"].final_drive_order == ((0, 0), (0, 1))
    assert scenarios["luns_entfernt"].partitions == scenarios["luns_grenze"].partitions
    assert scenarios["luns_entfernt"].drives == scenarios["luns_grenze"].drives


# Screen from the preliminary test (research.md R2) at the end of removing: the cursor
# mark stays behind the slot it was on last.
REMOVED_TABLE = _drive_table_lines([(0, 0), (0, 1)]) + ["", "  DRIVE HAS BEEN REMOVED.", "", "READY."]
REMOVED_TABLE[5] = REMOVED_TABLE[5][:8] + "<" + REMOVED_TABLE[5][9:]


def test_parse_drive_table_ignores_the_cursor_mark() -> None:
    from tools.vice_testdata.hdtools import parse_drive_table

    assert REMOVED_TABLE[5] == "  0   1 <   -   -     -   -     -   -"
    assert parse_drive_table(_screen(REMOVED_TABLE)) == ((0, 0), (0, 1))
    assert parse_drive_table(_screen(ADD01_TABLE)) == ((0, 0), (1, 0), (0, 1))


class _RemoveDriveSession(_AddDriveSession):
    """Stand-in session for „add drive“ v2.00 with „R“ (listing lines 1430–2150, research.md R1/R2)."""

    def __init__(self, table, outcome="ok") -> None:
        super().__init__(table, None, outcome=outcome)
        self.cursor = 0

    def _table(self) -> list[str]:
        lines = _drive_table_lines(self.table)
        row = 4 + self.cursor % 14
        column = self.cursor // 14 * 10 + 8
        lines[row] = lines[row].ljust(column + 1)
        lines[row] = lines[row][:column] + "<" + lines[row][column + 1:]
        return lines

    def _lines(self) -> list[str]:
        if self.state == "ask":
            return ["", "ADD OR REMOVE DRIVE (A/R)?"]
        if self.state == "warning":
            return ["WARNING: REMOVING A DRIVE FROM THE", "...", "CONTINUE (Y/N)?"]
        if self.state == "select":
            return self._table() + ["", "  USE THE CURSOR KEYS TO SELECT DRIVE", "  TO REMOVE - PRESS RETURN TO CONTINUE"]
        if self.state == "confirm":
            scsi_id, lun = self.table[self.cursor]
            return self._table() + ["", f"  REMOVE DEV. {scsi_id}  LUN. {lun}", "  ARE YOU SURE (Y/N)?"]
        if self.state == "system":
            return self._table() + ["", "  SORRY... THE SYSTEM DRIVE", "  CANNOT BE REMOVED.", "READY."]
        if self.state == "removed":
            return self._table() + ["", "  DRIVE HAS BEEN REMOVED.", "", "READY."]
        return super()._lines()

    def type(self, keys: str) -> None:
        self.typed.append(keys)
        if self.state == "ask" and keys == "R\r":
            self.state = "warning"
        elif self.state == "warning" and keys == "Y\r":
            self.state = "select"
        elif self.state == "select" and keys == "\x11":
            if self.cursor + 1 < len(self.table) and self.outcome != "stuck":
                self.cursor += 1
        elif self.state == "select" and keys == "\r":
            self.state = "system" if self.cursor == 0 else "confirm"
        elif self.state == "confirm" and keys == "Y":
            del self.table[self.cursor]
            self.state = "removed"
        elif self.state == "confirm" and keys == "N":
            self.state = "aborted"
        else:
            self.typed.pop()
            super().type(keys)

    def settle(self, seconds=0.3) -> None:
        pass


def test_remove_drive_selects_the_slot_and_returns_the_table(monkeypatch) -> None:
    from tools.vice_testdata import hdtools

    loaded = []
    monkeypatch.setattr(hdtools, "_load_program", lambda session, name, device, timeout=60.0: loaded.append(
        (name, device)))
    session = _RemoveDriveSession([(0, 0), (1, 0), (0, 1)])
    table = hdtools.remove_drive(session, (1, 0), 1)
    assert loaded == [("ADD DRIVE", hdtools.SYSTEM_DEVICE)]
    assert session.typed == ["RUN\r", "\r", "R\r", "Y\r", "\x11", "\r", "Y"]
    assert table == ((0, 0), (0, 1))


def test_remove_drive_moves_across_columns(monkeypatch) -> None:
    from tools.vice_testdata import hdtools

    monkeypatch.setattr(hdtools, "_load_program", lambda *args, **kwargs: None)
    entries = [(0, 0)] + [(i, l) for i in range(1, 7) for l in range(8)][:19]
    session = _RemoveDriveSession(entries)
    table = hdtools.remove_drive(session, entries[16], 16)
    assert session.typed.count("\x11") == 16
    assert table == tuple(entries[:16] + entries[17:])


def test_remove_drive_refuses_another_drive(monkeypatch) -> None:
    from tools.vice_testdata import hdtools

    monkeypatch.setattr(hdtools, "_load_program", lambda *args, **kwargs: None)
    session = _RemoveDriveSession([(0, 0), (0, 1), (1, 0)])
    with pytest.raises(hdtools.HdToolsError, match="will ID 0/LUN 1 entfernen statt ID 1/LUN 0; nichts entfernt"):
        hdtools.remove_drive(session, (1, 0), 1)
    assert session.typed[-1] == "N" and session.table == [(0, 0), (0, 1), (1, 0)]


def test_remove_drive_stops_when_the_cursor_does_not_reach_the_slot(monkeypatch) -> None:
    from tools.vice_testdata import hdtools

    monkeypatch.setattr(hdtools, "_load_program", lambda *args, **kwargs: None)
    session = _RemoveDriveSession([(0, 0), (1, 0), (0, 1)], outcome="stuck")
    with pytest.raises(hdtools.HdToolsError, match="Cursor"):
        hdtools.remove_drive(session, (1, 0), 1)
    assert "Y" not in session.typed


def test_remove_drive_without_config_mode_fails_at_once(monkeypatch) -> None:
    from tools.vice_testdata import hdtools

    monkeypatch.setattr(hdtools, "_load_program", lambda *args, **kwargs: None)
    session = _RemoveDriveSession([(0, 0), (1, 0)], outcome="nodevice")
    with pytest.raises(hdtools.ConfigModeError, match="Gerät 30 antwortet nicht"):
        hdtools.remove_drive(session, (1, 0), 1)
    assert session.typed == ["RUN\r", "\r"]


def test_remove_drive_never_selects_the_system_drive(monkeypatch) -> None:
    from tools.vice_testdata import hdtools

    monkeypatch.setattr(hdtools, "_load_program", lambda *args, **kwargs: None)
    with pytest.raises(ValueError):
        hdtools.remove_drive(_RemoveDriveSession([(0, 0), (1, 0)]), (0, 0), 0)


def test_expected_drive_order_and_values_with_removals() -> None:
    from tools.vice_testdata.expected import drive_order_deviation, expected_drive_order

    scenario = scenario_from_dict(_removing({"id": 1, "lun": 0}), "x")
    assert expected_drive_order(scenario) == ((0, 0), (0, 1))
    assert drive_order_deviation(scenario, ((0, 0), (0, 1))) is None
    assert "statt 0/0, 0/1" in drive_order_deviation(scenario, ((0, 0), (1, 0), (0, 1)))
    data = build_expected(scenario, "73", LUN_LISTING, ((0, 0), (0, 1)))
    assert data["scenario_values"]["removed_drives"] == [{"id": 1, "lun": 0}]
    assert data["c64"]["drives"] == [[0, 0], [0, 1]] and data["deviations"] == []
    without = build_expected(scenario_from_dict(_drives(*REMOVE_DRIVES), "x"), "73", LUN_LISTING,
                             ((0, 0), (1, 0), (0, 1)))
    assert "removed_drives" not in without["scenario_values"]


@pytest.mark.skipif(sys.version_info < (3, 11), reason="Werkzeug benötigt Python ≥ 3.11")
def test_checked_in_expected_values_have_no_removed_drives_except_luns_entfernt() -> None:
    """FR-008: earlier expected values get no new key."""
    import json

    real = Path(__file__).resolve().parent.parent / "test_data" / "real"
    for path in sorted(real.glob("*.expected.json")):
        values = json.loads(path.read_text(encoding="utf-8"))["scenario_values"]
        assert ("removed_drives" in values) == (path.name == "luns_entfernt.expected.json"), path.name


def _write_table(raw: Path, entries) -> None:
    data = bytearray(raw.read_bytes())
    slots = bytes(i * 16 + l for i, l in entries) + bytes([0xFF] * (56 - len(entries)))
    data[384 * 512 + 0x500:384 * 512 + 0x500 + 56] = slots
    raw.write_bytes(bytes(data))


def test_remove_drives_one_pass_per_entry_with_the_current_slot(tmp_path: Path, monkeypatch) -> None:
    import contextlib

    from tools.vice_testdata import build, hdtools

    scenario, raw, _side = _drive_set(tmp_path, ())
    scenario = scenario_from_dict(_removing({"id": 1, "lun": 0}, {"id": 0, "lun": 1},
                                            drives=REMOVE_DRIVES + ({"id": 2, "lun": 0, "size": "1 MiB"},),
                                            image_size="4 MiB"), "luns")
    table = [(0, 0), (1, 0), (0, 1), (2, 0)]
    calls = []

    def fake_remove(session, drive, slot):
        calls.append((drive, slot))
        table.remove(drive)
        return tuple(table)

    monkeypatch.setattr(hdtools, "remove_drive", fake_remove)
    lines = []
    result, restarts = build.remove_drives(scenario, raw, lambda: contextlib.nullcontext(None), lines.append)
    assert calls == [((1, 0), 1), ((0, 1), 1)]
    assert result == ((0, 0), (2, 0)) and restarts == 0
    assert any("Laufwerk ID 1/LUN 0 entfernt [1/2]" in line for line in lines)


def test_remove_drives_restarts_after_a_hang_and_reads_the_file(tmp_path: Path, monkeypatch) -> None:
    import contextlib

    from tools.vice_testdata import build, hdtools
    from tools.vice_testdata.screen import ScreenTimeout

    _scenario_, raw, _side = _drive_set(tmp_path, REMOVE_DRIVES)
    scenario = scenario_from_dict(_removing({"id": 1, "lun": 0}, image_size="4 MiB"), "luns")
    _write_table(raw, [(0, 0), (1, 0), (0, 1)])
    calls = []

    def fake_remove(session, drive, slot):
        calls.append(drive)
        if len(calls) == 1:
            raise hdtools.ConfigModeError("add drive: Gerät 30 antwortet nicht, Konfigurationsmodus nicht gesetzt")
        # Hang after writing: the drive is already missing from the table in the file.
        _write_table(raw, [(0, 0), (0, 1)])
        raise ScreenTimeout("Ende von add drive", "", 180)

    monkeypatch.setattr(hdtools, "remove_drive", fake_remove)
    lines, hangs = [], []
    result, restarts = build.remove_drives(scenario, raw, lambda: contextlib.nullcontext(None), lines.append,
                                           lambda session, error, number: hangs.append(number))
    assert calls == [(1, 0), (1, 0)]
    assert result == ((0, 0), (0, 1)) and restarts == 2 and hangs == [1, 2]
    assert any("Laufwerkstabelle aus der Datei gelesen" in line for line in lines)


def test_remove_drives_limits_restarts(tmp_path: Path, monkeypatch) -> None:
    import contextlib

    from tools.vice_testdata import build, hdtools
    from tools.vice_testdata.screen import ScreenTimeout

    _scenario_, raw, _side = _drive_set(tmp_path, REMOVE_DRIVES)
    scenario = scenario_from_dict(_removing({"id": 1, "lun": 0}, image_size="4 MiB"), "luns")
    _write_table(raw, [(0, 0), (1, 0), (0, 1)])

    def always_hangs(session, drive, slot):
        raise ScreenTimeout("Frage add/remove", "", 20)

    monkeypatch.setattr(hdtools, "remove_drive", always_hangs)
    with pytest.raises(ScreenTimeout):
        build.remove_drives(scenario, raw, lambda: contextlib.nullcontext(None), lambda _: None)


def test_remove_drives_stops_when_the_table_differs(tmp_path: Path, monkeypatch) -> None:
    import contextlib

    from tools.vice_testdata import build, hdtools

    _scenario_, raw, _side = _drive_set(tmp_path, REMOVE_DRIVES)
    scenario = scenario_from_dict(_removing({"id": 1, "lun": 0}, image_size="4 MiB"), "luns")
    monkeypatch.setattr(hdtools, "remove_drive", lambda session, drive, slot: ((0, 0), (1, 0)))
    with pytest.raises(build.BuildError, match="nichts abgelegt"):
        build.remove_drives(scenario, raw, lambda: contextlib.nullcontext(None), lambda _: None)


# --- Spec 021 FR-001: own package, standard library only -----------------------

def _imported_modules(path: Path) -> set[str]:
    """All absolutely imported modules of a file, also imports inside functions."""
    import ast

    names: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names |= {alias.name for alias in node.names}
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            names.add(node.module)
    return names


def _module_file(name: str) -> Path:
    parts = name.split(".")
    base = REPO / "src" if parts[0] == "cmd_partitionscout" else REPO
    candidate = base.joinpath(*parts)
    return candidate / "__init__.py" if candidate.is_dir() else candidate.with_suffix(".py")


def test_tool_needs_only_the_standard_library() -> None:
    """FR-001: the tool and the modules of the application it uses need no extra package (e.g. no PySide6)."""
    pending = [path for path in sorted((REPO / "tools" / "vice_testdata").glob("*.py"))]
    seen: set[Path] = set()
    foreign: dict[str, set[str]] = {}
    while pending:
        path = pending.pop()
        if path in seen:
            continue
        seen.add(path)
        for name in _imported_modules(path):
            top = name.split(".")[0]
            if top in sys.stdlib_module_names or name == "__future__":
                continue
            if top in ("tools", "cmd_partitionscout"):
                module = _module_file(name)
                assert module.exists(), f"{path.name}: Modul {name} nicht gefunden"
                pending.append(module)
                continue
            foreign.setdefault(str(path.relative_to(REPO)), set()).add(name)
    assert not foreign, f"Importe außerhalb der Standardbibliothek: {foreign}"
    assert any(path.parts[-2] == "cmd_partitionscout" for path in seen), "Prüfung erreicht die Module der Anwendung"


@pytest.mark.skipif(sys.version_info < (3, 11), reason="tomllib ab Python 3.11")
def test_tool_is_not_shipped_with_the_application() -> None:
    """FR-001: own package under tools/, not under src/, and not in the package of the application."""
    import tomllib

    config = tomllib.loads((REPO / "pyproject.toml").read_text(encoding="utf-8"))
    assert config["tool"]["setuptools"]["packages"]["find"]["where"] == ["src"]
    assert (REPO / "tools" / "vice_testdata" / "__init__.py").exists()
    assert not list((REPO / "src").rglob("vice_testdata"))


# --- Spec 022 FR-005: progress per step --------------------------------------

def test_every_step_is_reported_with_kind_number_name_duration_and_progress(monkeypatch) -> None:
    """FR-005: per step one line with kind, number, name, duration and progress, in file order."""
    import re

    _recorder, _restarts, lines = _run_steps(monkeypatch, {})
    pattern = re.compile(r"^    Partition (\d+) '([^']+)' (?:\((\w+)\) angelegt|gelöscht) \[(\d+)/10\] \(\d+\.\d s; lesen 0\.0\)$")
    found = [pattern.match(line) for line in lines]
    assert all(found), lines
    assert [(int(m[1]), m[2], m[3], int(m[4])) for m in found] == [
        (1, "ERSTE", "1541", 1), (2, "MITTE", "native", 2), (3, "DRITTE", "1581", 3), (4, "VIERTE", "1571", 4),
        (5, "LETZTE", "1541", 5), (2, "MITTE", None, 6), (5, "LETZTE", None, 7), (3, "DRITTE", None, 8),
        (2, "NEU2", "1581", 9), (6, "NEU6", "native", 10),
    ]


@pytest.mark.parametrize(("seconds", "text"), [(0.04, "0.0 s"), (12.84, "12.8 s"), (59.94, "59.9 s"),
                                                (60, "1 min 0 s"), (700.4, "11 min 40 s")])
def test_duration_text_switches_to_minutes(seconds, text) -> None:
    from tools.vice_testdata.build import duration_text

    assert duration_text(seconds) == text


def test_scenario_steps_report_their_title_and_duration() -> None:
    from tools.vice_testdata.build import _Steps

    lines: list[str] = []
    assert _Steps(lines.append, "klein").run("HD-DOS installiert", lambda: 42) == 42
    assert len(lines) == 1 and lines[0].startswith("  klein: HD-DOS installiert (") and lines[0].endswith(" s)")


# --- exact messages of scenario_from_dict and its parts (Spec 031, T025) -----------

@pytest.mark.parametrize("data, message", [
    (_scenario(farbe="rot"), "test.toml: (Datei): unbekannte Schlüssel ['farbe']"),
    ({"description": "Test"}, "test.toml: image_size: fehlt"),
    (_scenario(image_size=True), "test.toml: image_size: Zahl oder Text wie \"32 MiB\" erwartet"),
    (_scenario(expected_hints=["gut", " "]), "test.toml: expected_hints: Liste nicht leerer Texte erwartet"),
    (_scenario(expected_hints="gut"), "test.toml: expected_hints: Liste nicht leerer Texte erwartet"),
    (_scenario(partition="x"), "test.toml: partition: Liste von [[partition]] erwartet"),
    (_scenario(partition=["x"]), "test.toml: partition[0]: Tabelle erwartet"),
    (_scenario(partition=[{"number": 1, "name": "X", "type": "1541", "farbe": "rot"}]),
     "test.toml: partition[0]: unbekannte Schlüssel ['farbe']"),
    (_installs(first=_install(384, ALT, step=[])),
     "test.toml: install[0]: entweder [[partition]] oder [[step]], nicht beides"),
    (_installs(first={"start_block": 384, "partition": "x"}),
     "test.toml: install[0].partition: Liste von [[partition]] erwartet"),
    (_installs(first=_install(384, ALT, ALT)), "test.toml: install[0].partition[1].number: 1 ist doppelt"),
    (_installs(first="x"), "test.toml: install[0]: Tabelle erwartet"),
    (_installs(first={"start_block": None, "partition": [ALT]}), "test.toml: install[0].start_block: fehlt"),
])
def test_scenario_messages_stay_word_for_word(data, message) -> None:
    with pytest.raises(ScenarioError) as error:
        scenario_from_dict(data, "test", "test.toml")
    assert str(error.value) == message


def test_broken_toml_names_the_file(tmp_path: Path) -> None:
    from tools.vice_testdata.scenario import load_scenario

    path = tmp_path / "kaputt.toml"
    path.write_text('description = "offen\n', encoding="utf-8")
    with pytest.raises(ScenarioError) as error:
        load_scenario(path)
    assert (error.value.source, error.value.field) == ("kaputt.toml", "(Datei)")
    assert error.value.reason


def test_all_scenarios_match_their_snapshot() -> None:
    """Every scenario file, as checked ``Scenario`` objects (Spec 031, data-model.md "scenarios.json")."""
    from snapshots import assert_matches_snapshot, jsonable
    from tools.vice_testdata.scenario import load_all

    assert_matches_snapshot("scenarios", jsonable(load_all()))


class _StatusSession:
    """Shows the screens one after the other, like the C64 while it prints the status line."""

    def __init__(self, *screens: list[str]) -> None:
        self.screens = [_screen(lines) for lines in screens]

    def wait_ready(self):
        return self.screens[0]

    def type(self, keys: str) -> None:
        pass

    def wait(self, predicate, what, timeout=30.0):
        while not predicate(self.screens[0]):
            self.screens.pop(0)
        return self.screens[0]


def test_drive_status_reads_the_line_only_when_it_is_complete() -> None:
    """The ``ST=`` line can appear before PRINT has written it to the end (build of start_max, 17.12.2026)."""
    from tools.vice_testdata import hdtools

    session = _StatusSession(
        ["READY."],
        [""],
        ["RUN", "ST=73,CMD HD DOS V1"],
        ["RUN", "ST=73,CMD HD DOS V1.92,00,00", "READY."],
    )
    assert hdtools.drive_status(session) == "73, CMD HD DOS V1.92, 00, 00"
