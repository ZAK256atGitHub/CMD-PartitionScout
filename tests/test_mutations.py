"""Mutation tests based on real images (Spec 025, contracts/mutation-catalog.md)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

import mutations
import real_images
from log_coverage import assert_view_hints_in_log
from mutations import Expected, Mutation, prepare, set_bytes, structures, truncate
from snapshots import assert_matches_snapshot
from test_analysis_log_snapshots import snapshot_of


# --- test helpers (T008) ----------------------------------------------------

def test_structures_of_klein(pristine_image) -> None:
    s = structures(pristine_image("klein"))
    assert s.x_blocks == 384
    assert s.signature == (384 * 512 + 0x5F0, 384 * 512 + 0x600)
    assert s.config_block == (384 * 512 + 0x400, 384 * 512 + 0x600)
    assert s.table_pointer == 384 * 512 + 0x5E6
    assert s.drive_slot(1) == 384 * 512 + 0x501
    assert s.drive_slot_start(1) == (384 * 512 + 0x539, 384 * 512 + 0x571, 384 * 512 + 0x5A9)
    # Partition table at X*$200 + $10000 (sector $100 of the CMD HD).
    assert s.table_sector(0) == (384 * 512 + 0x10000, 384 * 512 + 0x10100)
    assert len(s.table_sectors) == 32
    assert s.entry(9) == (s.table_sectors[1] + 32, s.table_sectors[1] + 64)
    assert s.entry_field(1, "type") == (s.table_sectors[0] + 34, s.table_sectors[0] + 35)
    assert s.entry_field(1, "start") == (s.table_sectors[0] + 53, s.table_sectors[0] + 56)
    assert s.partition(0) == (384, 144)
    assert s.files == (("klein.dhd", 2 * 1024 * 1024),)


def test_structures_reads_the_entry_fields_the_parser_reads(pristine_image) -> None:
    path = pristine_image("alle_typen")
    s = structures(path)
    data = path.read_bytes()
    for number, (start, size) in s.partitions.items():
        low, high = s.entry_field(number, "start")
        assert int.from_bytes(data[low:high], "big") == start
        low, high = s.entry_field(number, "size")
        assert int.from_bytes(data[low:high], "big") == size


def test_structures_of_a_set_with_lun_files(pristine_image) -> None:
    s = structures(pristine_image("luns_grenze"))
    assert [name for name, _ in s.files] == ["luns_grenze.dhd", "luns_grenze.s01", "luns_grenze.s10"]
    assert s.file_size("s10") == 3 * 1024 * 1024
    with pytest.raises(ValueError):
        s.partition(99)
    with pytest.raises(ValueError):
        s.table_sector(32)


def test_building_blocks_change_exactly_what_they_say(pristine_image, tmp_path: Path) -> None:
    pristine = pristine_image("klein")
    original = pristine.read_bytes()
    s = structures(pristine)

    cut = Mutation("t-cut", "klein", mutations.TRUNCATE, truncate(lambda s: s.config_block[0] + 7), Expected("x", {}))
    path = prepare(cut, pristine, tmp_path / "cut")
    assert path.read_bytes() == original[:s.config_block[0] + 7]

    poke = Mutation("t-poke", "klein", mutations.SET_BYTES,
                    set_bytes(lambda s: s.device_address, mutations.flip), Expected("x", {}))
    path = prepare(poke, pristine, tmp_path / "poke")
    changed = path.read_bytes()
    assert len(changed) == len(original)
    assert changed[s.device_address] == original[s.device_address] ^ 0xFF
    assert changed[:s.device_address] == original[:s.device_address]
    assert changed[s.device_address + 1:] == original[s.device_address + 1:]
    assert pristine.read_bytes() == original  # the session copy stays untouched


def test_lun_building_blocks(pristine_image, tmp_path: Path) -> None:
    pristine = pristine_image("luns_grenze")
    apply = mutations.combine(
        mutations.remove("s01"),
        mutations.resize("s10", lambda s: 1000),
        mutations.add_file("s23", 4096),
    )
    path = prepare(Mutation("t-lun", "luns_grenze", mutations.LUN_FILE, apply, Expected("x", {})),
                   pristine, tmp_path / "set")
    names = sorted(p.name for p in path.parent.iterdir())
    assert names == ["luns_grenze.dhd", "luns_grenze.s10", "luns_grenze.s23"]
    assert (path.parent / "luns_grenze.s10").stat().st_size == 1000
    assert (path.parent / "luns_grenze.s23").stat().st_size == 4096


def test_prepare_never_writes_into_test_data(pristine_image) -> None:
    noop = Mutation("t-noop", "klein", mutations.TRUNCATE, truncate(lambda s: 0), Expected("x", {}))
    with pytest.raises(AssertionError):
        prepare(noop, pristine_image("klein"), mutations.TEST_DATA / "real")
    with pytest.raises(AssertionError):
        prepare(noop, pristine_image("klein"), mutations.TEST_DATA / "neu")
    assert not (mutations.TEST_DATA / "neu").exists()


def test_dhd_only_copies_only_the_dhd_file(pristine_image, tmp_path: Path) -> None:
    noop = Mutation("t-alone", "luns_grenze", mutations.SET_BYTES,
                    set_bytes(lambda s: s.device_address, mutations.flip), Expected("x", {}), dhd_only=True)
    path = prepare(noop, pristine_image("luns_grenze"), tmp_path / "alone")
    assert [p.name for p in path.parent.iterdir()] == ["luns_grenze.dhd"]


def test_sweep_values_are_three_distinct_changes() -> None:
    for original in (0x00, 0x01, 0x7F, 0x80, 0xFE, 0xFF):
        values = mutations.sweep_values(original)
        assert len(values) == 3 and len(set(values)) == 3 and original not in values


# --- US1: no crashes (T010–T014) ---------------------------------------------

from test_analysis_log import analyse  # noqa: E402  (the evaluation of the app, analyse_disk_set)

# Research R2: one evaluation takes about 1 ms on Linux. The limits only have to
# notice endless loops; reading fresh images is much slower on Windows (Spec 040).
MAX_SECONDS = 5.0 if sys.platform == "win32" else 0.5
SWEEP_SECONDS = 600 if sys.platform == "win32" else 60
SCENARIOS = sorted({m.scenario for m in mutations.CATALOG})


def _timed_analyse(path: Path):
    """Evaluate within the time limit.

    A busy computer can hold up a single run (seen on the Windows runner, Spec 040),
    so a slow evaluation only fails if it is slow again.
    """
    import time

    times: list[float] = []
    while True:
        started = time.perf_counter()
        log, sources = analyse(path)
        times.append(time.perf_counter() - started)
        if times[-1] <= MAX_SECONDS:
            return log, sources
        assert len(times) < 2, "Auswertung dauerte zweimal zu lange: " + ", ".join(f"{t:.2f} s" for t in times)


@pytest.mark.parametrize(("durations", "fails"), [((9.0, 0.0), False), ((9.0, 9.0), True)])
def test_only_repeated_slowness_fails(monkeypatch, tmp_path: Path, durations: tuple[float, ...], fails: bool) -> None:
    import time

    clock = [0.0]
    pending = list(durations)

    def slow_analyse(path: Path) -> tuple[str, str]:
        clock[0] += pending.pop(0)
        return "log", "sources"

    monkeypatch.setattr(time, "perf_counter", lambda: clock[0])
    monkeypatch.setitem(globals(), "analyse", slow_analyse)
    if fails:
        with pytest.raises(AssertionError, match="zweimal"):
            _timed_analyse(tmp_path)
    else:
        assert _timed_analyse(tmp_path) == ("log", "sources")
    assert not pending


def _pristine(pristine_image, mutation: Mutation, tmp_path: Path) -> Path:
    if not mutation.dhd_only:
        return pristine_image(mutation.scenario)
    # Only the DHD file: structures() must not see LUN files that are missing in the copy.
    alone = tmp_path / "pristine"
    alone.mkdir()
    source = pristine_image(mutation.scenario)
    target = alone / source.name
    real_images.copy_sparse(source, target)
    return target


@pytest.mark.parametrize("scenario", SCENARIOS)
def test_originals_have_no_errors(pristine_image, scenario: str) -> None:
    """FR-009: every error in the damaged image goes back to the damage."""
    log, _ = _timed_analyse(pristine_image(scenario))
    assert log.error_count == 0, [(s.title, s.result) for s in log.steps if s.severity == "error"]


def test_catalog_is_complete() -> None:
    """SC-001 and validation rules from data-model.md (Mutation)."""
    catalog = mutations.CATALOG
    names = [m.name for m in catalog]
    assert len(names) == len(set(names))
    assert len(catalog) >= 40
    scenarios = {m.scenario for m in catalog}
    assert len(scenarios) >= 4
    assert any(len(real_images.lun_images(name)) > 0 for name in scenarios)
    assert {m.kind for m in catalog} == set(mutations.KINDS)
    samples = [m for m in catalog if m.gui_sample]
    assert 5 <= len(samples) <= 8
    assert {m.kind for m in samples} == set(mutations.KINDS)
    # SC-003: every entry checks severity and keyword, not only the result.
    assert all(m.expected.severity and m.expected.keyword for m in catalog)
    # SC-005/FR-010: a current state that is deliberately recorded refers to an open point.
    open_items = (mutations.TEST_DATA.parent / "docs" / "OFFENE_PUNKTE.md").read_text(encoding="utf-8")
    for mutation in catalog:
        if mutation.expected.open_item:
            assert f"- [ ] {mutation.expected.open_item}" in open_items, (mutation.name, mutation.expected.open_item)


@pytest.mark.parametrize("mutation", mutations.CATALOG, ids=lambda m: m.name)
def test_mutation(pristine_image, tmp_path: Path, mutation: Mutation) -> None:
    """FR-006 to FR-008: no exception, limited time, expected result, coverage rule."""
    path = prepare(mutation, _pristine(pristine_image, mutation, tmp_path), tmp_path / "mutated")
    log, sources = _timed_analyse(path)
    mutations.check_expected(mutation.name, log, sources, mutation.expected)
    assert_view_hints_in_log(log, sources)
    # Spec 031 (research R4): the whole log stays the same while analysis_log is split up.
    assert_matches_snapshot(f"analysis_log-mutation-{mutation.name}", snapshot_of(log, path.parent, exports=False))


def test_byte_sweep_never_fails(pristine_image, tmp_path: Path) -> None:
    """FR-004: every byte of the configuration block and table sector 0/1, three values each."""
    import faulthandler

    source = pristine_image("folgesektoren")
    path = real_images.copy_sparse(source, tmp_path / source.name)
    failures: list[str] = []
    count = 0
    faulthandler.dump_traceback_later(SWEEP_SECONDS, exit=True)
    try:
        with path.open("r+b") as handle:
            for variant in mutations.sweep_variants(source):
                handle.seek(variant.offset)
                original = handle.read(1)
                handle.seek(variant.offset)
                handle.write(bytes([variant.value]))
                handle.flush()
                count += 1
                try:
                    _timed_analyse(path)
                except Exception as error:  # noqa: BLE001 – collect all errors and report them together
                    failures.append(f"${variant.offset:X} = ${variant.value:02X}: {error!r}")
                handle.seek(variant.offset)
                handle.write(original)
                handle.flush()
    finally:
        faulthandler.cancel_dump_traceback_later()
    assert count == 1024 * 3
    assert path.read_bytes() == source.read_bytes()
    assert not failures, f"{len(failures)} von {count} Varianten scheitern:\n" + "\n".join(failures[:20])
