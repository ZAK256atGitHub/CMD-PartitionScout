"""Run of ``build_scenario`` without VICE (Spec 021 FR-025, FR-025a).

VICE, HD-Tools and the X server are replaced by stand-ins. The
„installation“ puts a checked-in, scrubbed image into the work file;
everything after that (comparison with the scenario, scrubbing, expected
values, storing) runs for real.
"""

from __future__ import annotations

import re
import shutil
import sys
from pathlib import Path

import pytest

import real_images

pytestmark = pytest.mark.skipif(sys.version_info < (3, 11), reason="Werkzeug benötigt Python ≥ 3.11")

SCENARIO = "klein"
REPO = Path(__file__).resolve().parent.parent


class FakeXServer:
    def __init__(self) -> None:
        self.screenshots: list[Path] = []

    def screenshot(self, path: Path) -> None:
        self.screenshots.append(path)


class FakeSession:
    """Stands for ``ViceSession``: remembers the file and whether VICE was ended."""

    instances: list[FakeSession] = []

    def __init__(self, settings, xserver, image, system_disk=True, log_file=None, fixed_size=None) -> None:
        self.image = Path(image)
        self.system_disk = system_disk
        self.version = "3.9.0.0"
        self.monitor = None
        self.quit_called = False
        FakeSession.instances.append(self)

    def __enter__(self) -> FakeSession:
        return self

    def __exit__(self, *exc) -> None:
        return None

    def quit(self) -> None:
        self.quit_called = True


_DURATION = re.compile(r"\b\d+ min \d+ s\b|\b\d+\.\d s\b")


def normalised_line(line: str, folder: str) -> str:
    """A line of the generator without durations and without the run-specific folder."""
    return _DURATION.sub("<t>", line.replace(folder, "<ordner>"))


def _settings(tmp_path: Path):
    from tools.vice_testdata.config import Settings

    return Settings(
        x64sc=Path("x64sc"), vice_version_expected="3.9", user_rom_dir=tmp_path / "roms",
        system_disk=tmp_path / "system.d64", system_disk_drive_type=1541, xvfb=Path("Xvfb"),
        workdir=tmp_path / "work", click_drive_led=(0, 0), click_config_item=(0, 0),
        repo_root=tmp_path / "repo",
    )


def _copy_checked_in(settings, names: tuple[str, ...] = (SCENARIO,)) -> None:
    """Put the manifest and the files of the scenarios under ``real_dir`` as checked in."""
    real = settings.real_dir
    real.mkdir(parents=True)
    shutil.copyfile(real_images.MANIFEST, real / "manifest.json")
    for name in names:
        for file_name in (f"{name}.dhd.xz", f"{name}.expected.json", *real_images.lun_images(name)):
            shutil.copyfile(real_images.REAL_DIR / file_name, real / file_name)


def _snapshot(folder: Path) -> dict[str, bytes]:
    return {path.name: path.read_bytes() for path in sorted(folder.iterdir())} if folder.exists() else {}


class Pipeline:
    """A scenario with stand-ins; ``failures`` attaches an exception to a step."""

    def __init__(self, tmp_path: Path, monkeypatch, real_image, name: str, **scenario_changes) -> None:
        from dataclasses import replace

        from tools.vice_testdata import build, hdtools
        from tools.vice_testdata.expected import NO_RESPONSE, C64Partition
        from tools.vice_testdata.scenario import load_scenario
        from tools.vice_testdata.screen import ScreenTimeout

        image = real_image(name)
        stored = image.expected["c64"]
        FakeSession.instances = []
        self.calls: list[str] = []
        self.failures: dict[str, BaseException] = {}
        self.drive_calls: list[tuple] = []
        table: list[tuple[int, int]] = []

        def step(step_name: str, result=None):
            def run(*args, **kwargs):
                self.calls.append(step_name)
                if step_name in self.failures:
                    raise self.failures[step_name]
                return result(*args) if callable(result) else result
            return run

        def install(session, *args):
            shutil.copyfile(image.path, session.image)

        def add_drive(session, drive):
            self.drive_calls.append(("add", (drive.scsi_id, drive.lun)))
            table.append((drive.scsi_id, drive.lun))
            return ((0, 0), *table)

        def remove_drive(session, key, slot):
            self.drive_calls.append(("remove", key, slot))
            table.remove(key)
            return ((0, 0), *table)

        def status(*_):
            if stored["drive_status"] == NO_RESPONSE:
                raise ScreenTimeout("Status", "", 10)
            return stored["drive_status"]

        self.listing = tuple(C64Partition(p["number"], p["name"], p["type_text"]) for p in stored["partitions"])
        monkeypatch.setattr(build, "ViceSession", FakeSession)
        for step_name, result in (
            ("install_dos", install), ("enter_config_mode", 0), ("click_config_mode", 0),
            ("click_install_mode", 0), ("create_partition", {}), ("delete_partition", {}), ("leave_hdtools", None),
            ("add_drive", add_drive), ("remove_drive", remove_drive), ("drive_status", status),
            ("read_partition_dir", lambda *_: self.listing),
        ):
            monkeypatch.setattr(hdtools, step_name, step(step_name, result))

        self.settings = _settings(tmp_path)
        scenario = load_scenario(REPO / "tools" / "vice_testdata" / "scenarios" / f"{name}.toml")
        self.scenario = replace(scenario, **scenario_changes)
        self.xserver = FakeXServer()
        self.lines: list[str] = []
        self.diag = tmp_path / "diag"

    def run(self):
        from tools.vice_testdata import build

        return build.build_scenario(self.settings, self.scenario, self.xserver, self.diag, out=self.lines.append)

    def record(self, result) -> dict:
        """Everything a run did, as JSON data for a snapshot (Spec 031, data-model.md "build-<szenario>.json")."""
        folder = str(self.settings.workdir.parent)
        return {
            "calls": list(self.calls),
            "drive_calls": [list(call) for call in self.drive_calls],
            "sessions": [[session.image.name, session.system_disk, session.quit_called]
                         for session in FakeSession.instances],
            "lines": [normalised_line(line, folder) for line in self.lines],
            "result": [result.scenario, result.status, normalised_line(result.message, folder),
                       [normalised_line(text, folder) for text in result.warnings]],
        }


@pytest.fixture
def make_pipeline(tmp_path: Path, monkeypatch, real_image):
    return lambda name, **changes: Pipeline(tmp_path, monkeypatch, real_image, name, **changes)


@pytest.fixture
def pipeline(make_pipeline):
    return make_pipeline(SCENARIO)


def test_build_without_vice_reports_unchanged_for_the_checked_in_scenario(pipeline) -> None:
    """FR-025a: same result as checked in → UNVERÄNDERT, no byte under test_data/real/ changes."""
    from tools.vice_testdata.build import UNCHANGED

    _copy_checked_in(pipeline.settings)
    before = _snapshot(pipeline.settings.real_dir)
    result = pipeline.run()
    assert (result.status, result.message) == (UNCHANGED, "")
    assert _snapshot(pipeline.settings.real_dir) == before
    assert pipeline.calls.count("create_partition") == 3
    assert all(session.image.parent == pipeline.settings.raw_dir for session in FakeSession.instances)


def test_build_stores_a_new_scenario_only_at_the_end(pipeline, monkeypatch) -> None:
    """FR-025: image, expected values and manifest only appear after the last step, and they are correct."""
    from tools.vice_testdata.build import OK
    from tools.vice_testdata.manifest import Manifest, verify_entry

    real = pipeline.settings.real_dir
    seen: list[dict[str, bytes]] = []
    original = pipeline.listing

    def remember(*_):
        seen.append(_snapshot(real))
        return original

    from tools.vice_testdata import hdtools

    monkeypatch.setattr(hdtools, "read_partition_dir", remember)
    result = pipeline.run()
    assert result.status == OK, result.message
    assert seen == [{}], "vor dem Auslesen von $=P liegt noch nichts unter test_data/real/"
    assert {path.name for path in real.iterdir()} == {"manifest.json", f"{SCENARIO}.dhd.xz",
                                                      f"{SCENARIO}.expected.json"}
    assert (real / f"{SCENARIO}.expected.json").read_bytes() == (
        real_images.REAL_DIR / f"{SCENARIO}.expected.json").read_bytes()
    entry = Manifest.load(real / "manifest.json").scenarios[SCENARIO]
    assert entry.sha256_scrubbed == real_images.manifest_entry(SCENARIO)["sha256_scrubbed"]
    verify_entry(real, entry)
    assert (pipeline.settings.raw_dir / f"{SCENARIO}.dhd").exists(), "Rohabbild bleibt im Arbeitsordner"


def _wrong_listing(*_):
    from tools.vice_testdata.expected import C64Partition

    return (C64Partition(0, "SYSTEM", "SYS"),)


def _hdtools_error(text: str):
    from tools.vice_testdata import hdtools

    return hdtools.HdToolsError(text)


def _config_mode_error():
    from tools.vice_testdata import hdtools

    return hdtools.ConfigModeError("Konfigurationsmodus nicht gesetzt")


def _screen_timeout():
    from tools.vice_testdata.screen import ScreenTimeout

    return ScreenTimeout("Status", "kein Status", 30)


def _scrub_error():
    from tools.vice_testdata.scrub import ScrubError

    return ScrubError("Auswertung nach dem Scrubben anders")


# (step, replacement in build instead of a stand-in step, factory of the exception)
FAILURES = {
    "install_dos": (None, lambda: _hdtools_error("create sys fehlgeschlagen")),
    "enter_config_mode": (None, _config_mode_error),
    "create_partition": (None, lambda: _hdtools_error("Partition nicht angelegt")),
    "leave_hdtools": (None, lambda: _hdtools_error("HD-Tools nicht beendet")),
    "drive_status": (None, _screen_timeout),
    "read_partition_dir": (None, lambda: OSError("Speicher nicht lesbar")),
    "scrub_generated": ("scrub_generated", _scrub_error),
    "pack_xz": ("pack_xz", lambda: OSError("Platte voll")),
}


@pytest.mark.parametrize("stage", [*FAILURES, "wrong_listing"])
def test_failed_build_leaves_the_checked_in_files_unchanged(pipeline, monkeypatch, stage) -> None:
    """FR-025: if a step fails, the previous files stay byte-identical, and there is a diagnosis."""
    from tools.vice_testdata import build, hdtools
    from tools.vice_testdata.build import FAILED

    _copy_checked_in(pipeline.settings)
    # Previous version deliberately differs from the new result, so that a replacement would show
    (pipeline.settings.real_dir / f"{SCENARIO}.expected.json").write_text("{}\n", encoding="utf-8")
    before = _snapshot(pipeline.settings.real_dir)

    if stage == "wrong_listing":
        monkeypatch.setattr(hdtools, "read_partition_dir", _wrong_listing)
    else:
        target, make_error = FAILURES[stage]
        if target is None:
            pipeline.failures[stage] = make_error()
        else:
            def fails(*_args, **_kwargs):
                raise make_error()
            monkeypatch.setattr(build, target, fails)

    result = pipeline.run()
    assert result.status == FAILED
    assert result.message
    assert _snapshot(pipeline.settings.real_dir) == before
    assert (result.diag / "fehler.txt").exists()
    assert pipeline.xserver.screenshots == [result.diag / "fehler.png"]


def test_interrupted_build_stops_vice_and_leaves_the_files_unchanged(pipeline) -> None:
    """FR-025, FR-017: Ctrl+C in the middle of the steps ends VICE, test_data/real/ stays the same."""
    _copy_checked_in(pipeline.settings)
    before = _snapshot(pipeline.settings.real_dir)
    pipeline.failures["create_partition"] = KeyboardInterrupt()
    with pytest.raises(KeyboardInterrupt):
        pipeline.run()
    assert _snapshot(pipeline.settings.real_dir) == before
    assert FakeSession.instances[-1].quit_called


def test_changed_image_is_stored_with_the_differing_ranges(pipeline) -> None:
    """FR-025a: if the scrubbed image differs from the previous version, the tool warns with the byte ranges."""
    from tools.vice_testdata.build import OK
    from tools.vice_testdata.manifest import Manifest, pack_xz, unpack_xz

    _copy_checked_in(pipeline.settings)
    image_path = pipeline.settings.real_dir / f"{SCENARIO}.dhd.xz"
    data = bytearray(unpack_xz(image_path))
    zero_end = real_images.manifest_entry(SCENARIO)["zero_ranges"][0][1]
    data[zero_end - 2] ^= 0xFF  # one byte in the zeroed area of the previous version
    image_path.write_bytes(pack_xz(bytes(data)))

    result = pipeline.run()
    assert result.status == OK
    assert any(w.startswith("Abweichung zur Vorfassung") for w in result.warnings)
    entry = Manifest.load(pipeline.settings.real_dir / "manifest.json").scenarios[SCENARIO]
    assert entry.rebuild_difference == ((zero_end - 2, zero_end - 1),)
    assert unpack_xz(image_path) != bytes(data)


def test_same_image_with_changed_expected_values_keeps_the_creation_date(pipeline) -> None:
    """FR-025a: if the image stays the same, the manifest entry keeps its creation date."""
    from tools.vice_testdata.build import OK
    from tools.vice_testdata.manifest import Manifest

    _copy_checked_in(pipeline.settings)
    (pipeline.settings.real_dir / f"{SCENARIO}.expected.json").write_text("{}\n", encoding="utf-8")
    result = pipeline.run()
    assert result.status == OK
    entry = Manifest.load(pipeline.settings.real_dir / "manifest.json").scenarios[SCENARIO]
    assert entry.created == real_images.manifest_entry(SCENARIO)["created"]
    assert entry.rebuild_difference is None
    assert not result.warnings


# --- drives (Spec 024, 027) and several installations (Spec 026) -------------------

def _no_temporary_files(folder: Path) -> bool:
    return not list(folder.glob("*.tmp"))


def test_lun_scenario_adds_the_drives_before_the_steps(make_pipeline) -> None:
    """Spec 024: add drives in scenario order, then partitions; same result → UNVERÄNDERT."""
    from tools.vice_testdata.build import UNCHANGED

    p = make_pipeline("luns_grenze")
    _copy_checked_in(p.settings, ("luns_grenze",))
    before = _snapshot(p.settings.real_dir)
    result = p.run()
    assert (result.status, result.message) == (UNCHANGED, "")
    assert _snapshot(p.settings.real_dir) == before
    assert p.drive_calls == [("add", (1, 0)), ("add", (0, 1))]
    first_step = p.calls.index("create_partition")
    assert p.calls[:first_step].count("add_drive") == 2
    assert _no_temporary_files(p.settings.tmp_dir)


def test_drives_before_steps_splits_the_drives(make_pipeline) -> None:
    """Spec 024 (``drives_before_steps``): first part of the drives, then the steps, then the rest."""
    p = make_pipeline("luns_grenze", drives_before_steps=1)
    _copy_checked_in(p.settings, ("luns_grenze",))
    result = p.run()
    assert result.status in ("OK", "UNVERÄNDERT"), result.message
    adds = [index for index, name in enumerate(p.calls) if name == "add_drive"]
    steps = [index for index, name in enumerate(p.calls) if name == "create_partition"]
    assert adds[0] < steps[0] < steps[-1] < adds[1]


def test_removed_drive_is_taken_out_after_all_steps(make_pipeline) -> None:
    """Spec 027: ``[[remove_drive]]`` removes ID 1/LUN 0 from slot 1 after all steps; the file stays."""
    from tools.vice_testdata.build import UNCHANGED

    p = make_pipeline("luns_entfernt")
    _copy_checked_in(p.settings, ("luns_entfernt",))
    result = p.run()
    assert (result.status, result.message) == (UNCHANGED, "")
    assert p.drive_calls[-1] == ("remove", (1, 0), 1)
    assert p.calls.index("remove_drive") > max(i for i, name in enumerate(p.calls) if name == "create_partition")


def test_new_lun_scenario_is_stored_with_its_lun_files(make_pipeline) -> None:
    """FR-025, Spec 024 FR-007: image, LUN files, expected values and manifest, no leftovers in the work folder."""
    from tools.vice_testdata.build import OK
    from tools.vice_testdata.manifest import Manifest, verify_entry

    p = make_pipeline("luns_grenze")
    result = p.run()
    assert result.status == OK, result.message
    real = p.settings.real_dir
    assert {path.name for path in real.iterdir()} == {
        "manifest.json", "luns_grenze.dhd.xz", "luns_grenze.expected.json", "luns_grenze.s01.xz", "luns_grenze.s10.xz"}
    verify_entry(real, Manifest.load(real / "manifest.json").scenarios["luns_grenze"])
    assert not list(p.settings.tmp_dir.glob("*.xz*"))


def test_failure_while_storing_a_lun_scenario_changes_no_file(make_pipeline, monkeypatch) -> None:
    """FR-025 (bug fix 17.12.2026): if storing fails after packing the LUN files, everything stays the same.

    Before, the LUN files were already moved to ``test_data/real/`` before
    the image was packed.
    """
    from tools.vice_testdata import build
    from tools.vice_testdata.build import FAILED

    p = make_pipeline("luns_grenze")
    _copy_checked_in(p.settings, ("luns_grenze",))
    real = p.settings.real_dir
    for lun in ("luns_grenze.s01.xz", "luns_grenze.s10.xz"):
        (real / lun).write_bytes(b"Vorfassung")  # different from the new result
    before = _snapshot(real)

    def pack_fails(*_):
        raise OSError("Platte voll")

    monkeypatch.setattr(build, "pack_xz", pack_fails)
    result = p.run()
    assert (result.status, result.message) == (FAILED, "Platte voll")
    assert _snapshot(real) == before
    assert _no_temporary_files(real)


def test_damaged_lun_file_is_replaced(make_pipeline) -> None:
    """FR-025a (bug fix 17.12.2026): a damaged LUN file under test_data/real/ gives no UNVERÄNDERT.

    Before, it only counted that the file exists and the manifest entry is the same.
    """
    from tools.vice_testdata.build import OK

    p = make_pipeline("luns_grenze")
    _copy_checked_in(p.settings, ("luns_grenze",))
    real = p.settings.real_dir
    original = (real / "luns_grenze.s10.xz").read_bytes()
    (real / "luns_grenze.s10.xz").write_bytes(b"kaputt")
    result = p.run()
    assert result.status == OK, result.message
    assert (real / "luns_grenze.s10.xz").read_bytes() == original
    from tools.vice_testdata.manifest import Manifest

    entry = Manifest.load(real / "manifest.json").scenarios["luns_grenze"]
    stored = real_images.manifest_entry("luns_grenze")
    assert entry.created == stored["created"]  # image the same → creation date stays
    assert [item.sha256_scrubbed for item in entry.lun_files] == [
        item["sha256_scrubbed"] for item in stored["lun_files"]]


def test_failure_while_writing_the_manifest_changes_no_file(make_pipeline, monkeypatch) -> None:
    """FR-025: an error while preparing the manifest, after image and expected values, changes nothing either."""
    from tools.vice_testdata import build
    from tools.vice_testdata.build import FAILED

    p = make_pipeline("luns_grenze")
    _copy_checked_in(p.settings, ("luns_grenze",))
    real = p.settings.real_dir
    (real / "luns_grenze.expected.json").write_text("{}\n", encoding="utf-8")
    before = _snapshot(real)
    original = build.stable_json_text
    calls = []

    def text_fails(data):
        calls.append(data)
        if len(calls) == 2:  # 1. expected values (in build_scenario), 2. manifest (in _store)
            raise OSError("Manifest nicht schreibbar")
        return original(data)

    monkeypatch.setattr(build, "stable_json_text", text_fails)
    result = p.run()
    assert result.status == FAILED
    assert _snapshot(real) == before
    assert _no_temporary_files(real)


def test_failed_add_drive_leaves_the_files_unchanged(make_pipeline) -> None:
    from tools.vice_testdata import hdtools
    from tools.vice_testdata.build import FAILED

    p = make_pipeline("luns_grenze")
    _copy_checked_in(p.settings, ("luns_grenze",))
    before = _snapshot(p.settings.real_dir)
    p.failures["add_drive"] = hdtools.HdToolsError("add drive meldet einen Fehler")
    result = p.run()
    assert result.status == FAILED
    assert _snapshot(p.settings.real_dir) == before


def test_composed_scenario_installs_twice_and_composes(make_pipeline) -> None:
    """Spec 026 (``install_mode = "compose"``): two installations in two files, then composed."""
    from tools.vice_testdata.build import UNCHANGED

    p = make_pipeline("altes_system")
    _copy_checked_in(p.settings, ("altes_system",))
    result = p.run()
    assert (result.status, result.message) == (UNCHANGED, "")
    installs = [s.image.name for s in FakeSession.instances if s.system_disk][:2]
    assert p.calls.count("install_dos") == 2
    assert {"altes_system.dhd", "altes_system.oben.dhd"} <= {s.image.name for s in FakeSession.instances}
    assert installs[0] == "altes_system.dhd"
    assert any("zusammengesetzt bei Block 4096" in line for line in p.lines)


def test_compose_refuses_a_lower_partition_above_the_upper_start(make_pipeline) -> None:
    """Spec 026: if a partition of the lower installation reaches beyond the upper start block, nothing is stored."""
    from dataclasses import replace

    from tools.vice_testdata.build import FAILED

    p = make_pipeline("altes_system")
    first, second = p.scenario.installs
    p.scenario = replace(p.scenario, installs=(first, replace(second, start_block=400)))
    result = p.run()
    assert result.status == FAILED
    assert "über dem Startblock 400" in result.message
    assert not p.settings.real_dir.exists()


def test_aborted_reinstall_records_no_response(make_pipeline) -> None:
    """Spec 026 (``install_mode = "reinstall"``): installation mode, afterwards the drive does not respond; no $=P."""
    from tools.vice_testdata.build import UNCHANGED

    p = make_pipeline("neuinstallation_abgebrochen")
    _copy_checked_in(p.settings, ("neuinstallation_abgebrochen",))
    result = p.run()
    assert (result.status, result.message) == (UNCHANGED, "")
    assert p.calls.count("click_install_mode") == 1
    assert "read_partition_dir" not in p.calls
    assert any("Laufwerk antwortet nicht" in line for line in p.lines)


# --- branches of build_scenario without a real VICE (Spec 031, T024) --------------

def _fails_once(monkeypatch, name: str, error: BaseException, at_call: int = 1) -> None:
    """Make the stand-in ``hdtools.<name>`` raise ``error`` once, at its ``at_call``-th call."""
    from tools.vice_testdata import hdtools

    stand_in = getattr(hdtools, name)
    count = [0]

    def run(*args, **kwargs):
        count[0] += 1
        if count[0] == at_call:
            raise error
        return stand_in(*args, **kwargs)

    monkeypatch.setattr(hdtools, name, run)


def test_old_lun_folder_is_cleared_before_the_build(make_pipeline) -> None:
    from tools.vice_testdata.build import UNCHANGED

    p = make_pipeline("luns_grenze")
    _copy_checked_in(p.settings, ("luns_grenze",))
    stale = p.settings.luns_dir / "luns_grenze" / "alt.s99"
    stale.parent.mkdir(parents=True)
    stale.write_bytes(b"alt")
    result = p.run()
    assert (result.status, result.message) == (UNCHANGED, "")
    assert not stale.exists()


def test_repeated_click_on_the_drive_display_is_reported(make_pipeline, monkeypatch) -> None:
    from tools.vice_testdata import hdtools

    p = make_pipeline("luns_grenze")
    _copy_checked_in(p.settings, ("luns_grenze",))
    monkeypatch.setattr(hdtools, "click_config_mode", lambda *_: 2)
    p.run()
    assert "    Klick auf die Laufwerksanzeige 2-mal wiederholt (Menü nicht geöffnet)" in p.lines


def test_hang_in_the_partition_steps_restarts_vice_and_warns(pipeline, monkeypatch) -> None:
    from tools.vice_testdata import hdtools
    from tools.vice_testdata.build import OK, UNCHANGED

    _copy_checked_in(pipeline.settings)
    _fails_once(monkeypatch, "create_partition", hdtools.HangError("HD-Tools hängt"), at_call=2)
    result = pipeline.run()
    assert result.status in (OK, UNCHANGED), result.message
    assert result.warnings == ("1 VICE-Neustart(s) wegen hängendem HD-Tools",)
    assert "    HD-Tools hängt; VICE wird neu gestartet (1/5)" in pipeline.lines
    assert pipeline.calls.count("enter_config_mode") == 2


def test_hang_in_the_steps_of_an_installation_warns(make_pipeline, monkeypatch) -> None:
    from tools.vice_testdata import hdtools

    p = make_pipeline("altes_system")
    _copy_checked_in(p.settings, ("altes_system",))
    _fails_once(monkeypatch, "create_partition", hdtools.HangError("HD-Tools hängt"))
    result = p.run()
    assert result.warnings == ("1 VICE-Neustart(s) wegen hängendem HD-Tools",)


def test_other_vice_version_is_a_warning(pipeline) -> None:
    from dataclasses import replace

    from tools.vice_testdata.build import UNCHANGED

    _copy_checked_in(pipeline.settings)
    pipeline.settings = replace(pipeline.settings, vice_version_expected="3.10")
    result = pipeline.run()
    assert result.status == UNCHANGED
    assert result.warnings == ("VICE-Version 3.9.0.0 statt 3.10",)
    assert f"  WARNUNG {SCENARIO}: VICE-Version 3.9.0.0 statt 3.10" in pipeline.lines


def test_hang_in_add_drive_saves_a_diagnosis_and_warns(make_pipeline, monkeypatch) -> None:
    """The second drive hangs once; afterwards it is already in the table of the file."""
    from tools.vice_testdata.build import UNCHANGED
    from tools.vice_testdata.screen import ScreenTimeout

    p = make_pipeline("luns_grenze")
    _copy_checked_in(p.settings, ("luns_grenze",))
    p.diag.mkdir(parents=True)
    (p.diag / "config-1-vorher.png").write_bytes(b"png")
    _fails_once(monkeypatch, "add_drive", ScreenTimeout("ADD DRIVE", "Bildschirm", 10), at_call=2)
    result = p.run()
    assert (result.status, result.message) == (UNCHANGED, "")
    assert result.warnings == ("1 VICE-Neustart(s) wegen hängendem add drive",)
    hang = p.diag / "haenger-add-drive-1"
    assert (hang / "config-1-vorher.png").read_bytes() == b"png"
    assert (hang / "fehler.txt").exists()
    assert not (hang / "config-2-menue.png").exists()
    assert any("Laufwerk steht aber schon in der Tabelle (1/5)" in line for line in p.lines)


def test_all_drives_after_the_steps_when_none_come_before(make_pipeline) -> None:
    p = make_pipeline("luns_grenze", drives_before_steps=0)
    _copy_checked_in(p.settings, ("luns_grenze",))
    result = p.run()
    assert result.status in ("OK", "UNVERÄNDERT"), result.message
    adds = [index for index, name in enumerate(p.calls) if name == "add_drive"]
    steps = [index for index, name in enumerate(p.calls) if name == "create_partition"]
    assert steps[-1] < adds[0]
    assert not any(line.endswith("0 Laufwerke eingetragen") for line in p.lines)
    assert any("2 Laufwerke nach den Partitionsschritten eingetragen" in line for line in p.lines)


def test_hang_while_removing_a_drive_saves_a_diagnosis_and_warns(make_pipeline, monkeypatch) -> None:
    from tools.vice_testdata.build import UNCHANGED
    from tools.vice_testdata.screen import ScreenTimeout

    p = make_pipeline("luns_entfernt")
    _copy_checked_in(p.settings, ("luns_entfernt",))
    _fails_once(monkeypatch, "remove_drive", ScreenTimeout("REMOVE", "Bildschirm", 10))
    result = p.run()
    assert (result.status, result.message) == (UNCHANGED, "")
    assert result.warnings == ("1 VICE-Neustart(s) wegen hängendem add drive (Entfernen)",)
    assert (p.diag / "haenger-remove-drive-1" / "fehler.txt").exists()


def test_wrong_drive_order_stores_nothing(make_pipeline, monkeypatch) -> None:
    from tools.vice_testdata import build
    from tools.vice_testdata.build import FAILED

    p = make_pipeline("luns_grenze")
    monkeypatch.setattr(build, "drive_order_deviation", lambda *_: "Reihenfolge vertauscht")
    result = p.run()
    assert result.status == FAILED
    assert result.message == "Reihenfolge vertauscht; nichts abgelegt"
    assert not p.settings.real_dir.exists()
    assert FakeSession.instances[-1].quit_called


def test_wrong_lun_files_store_nothing(make_pipeline, monkeypatch) -> None:
    from tools.vice_testdata import build
    from tools.vice_testdata.build import FAILED

    p = make_pipeline("luns_grenze")
    monkeypatch.setattr(build, "find_lun_files", lambda raw: [None])
    result = p.run()
    assert result.status == FAILED
    assert result.message == "LUN-Dateien [] statt ['luns_grenze.s01', 'luns_grenze.s10']; nichts abgelegt"
    assert not p.settings.real_dir.exists()
    assert FakeSession.instances[-1].quit_called


def test_deviations_of_the_expected_values_are_warnings(pipeline, monkeypatch) -> None:
    from tools.vice_testdata import build

    real_build_expected = build.build_expected

    def with_deviation(*args):
        expected = real_build_expected(*args)
        expected["deviations"] = [*expected["deviations"], "Name weicht ab"]
        return expected

    monkeypatch.setattr(build, "build_expected", with_deviation)
    result = pipeline.run()
    assert result.warnings == ("Name weicht ab",)
    assert f"  WARNUNG {SCENARIO}: Name weicht ab" in pipeline.lines


def test_partition_not_beyond_the_file_end_stores_nothing(make_pipeline) -> None:
    from tools.vice_testdata.build import FAILED

    p = make_pipeline(SCENARIO, expect_beyond_end=True)
    result = p.run()
    assert result.status == FAILED
    last = p.scenario.partitions[-1].number
    assert result.message == f"Partition {last} reicht nicht über das Dateiende hinaus (FR-008)"
    assert not p.settings.real_dir.exists()
    # The last VICE (status and $=P) has already ended on its own; there is nothing left to quit.
    assert not any(session.quit_called for session in FakeSession.instances)
