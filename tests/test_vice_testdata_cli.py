"""Command line ``python -m tools.vice_testdata`` without VICE (Spec 021 FR-002, contracts/cli.md).

``build`` runs with stand-ins for settings, X server and the run per
scenario; ``scrub`` runs for real on a copy of a checked-in set.
"""

from __future__ import annotations

import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import pytest

from tools.vice_testdata import cli
from tools.vice_testdata.cli import EXIT_FAILED, EXIT_INTERRUPTED, EXIT_OK, EXIT_USAGE, main

REPO = Path(__file__).resolve().parent.parent
needs_tomllib = pytest.mark.skipif(sys.version_info < (3, 11), reason="Werkzeug benötigt Python ≥ 3.11")


# --- help --------------------------------------------------------------------------

def test_without_arguments_shows_the_help(capsys) -> None:
    assert main([]) == EXIT_OK
    out = capsys.readouterr().out
    assert "python -m tools.vice_testdata" in out
    assert "build" in out and "scrub" in out


@pytest.mark.parametrize("argv", [["--help"], ["build", "--help"], ["scrub", "--help"]])
def test_help_option_shows_the_help(capsys, argv) -> None:
    with pytest.raises(SystemExit) as exit_info:
        main(argv)
    assert exit_info.value.code == 0
    assert "usage: python -m tools.vice_testdata" in capsys.readouterr().out


def test_module_can_be_started_with_python_m() -> None:
    """FR-002: call via ``python -m tools.vice_testdata``."""
    done = subprocess.run([sys.executable, "-m", "tools.vice_testdata", "--help"], cwd=REPO,
                          capture_output=True, encoding="utf-8", errors="replace", timeout=60)
    assert done.returncode == 0, done.stderr
    assert "build" in done.stdout and "scrub" in done.stdout


def test_unknown_command_is_a_usage_error(capsys) -> None:
    with pytest.raises(SystemExit) as exit_info:
        main(["zaubern"])
    assert exit_info.value.code == EXIT_USAGE


# --- build: checking the arguments ----------------------------------------------

@needs_tomllib
def test_build_list_names_every_scenario(capsys) -> None:
    from tools.vice_testdata.scenario import load_all

    assert main(["build", "--list"]) == EXIT_OK
    lines = capsys.readouterr().out.splitlines()
    scenarios = load_all()
    assert [line.split()[0] for line in lines] == list(scenarios)
    assert all(scenarios[line.split()[0]].description in line for line in lines)


@needs_tomllib
@pytest.mark.parametrize("argv", [["build"], ["build", "--all", "leer"]])
def test_build_needs_either_names_or_all(capsys, argv) -> None:
    assert main(argv) == EXIT_USAGE
    assert "FEHLER: entweder Szenarionamen oder --all angeben" in capsys.readouterr().err


@needs_tomllib
def test_build_rejects_unknown_scenarios(capsys) -> None:
    assert main(["build", "leer", "gibtsnicht"]) == EXIT_USAGE
    err = capsys.readouterr().err
    assert "unbekannte Szenarien: gibtsnicht" in err
    assert "leer" in err.split("vorhanden:")[1]


@needs_tomllib
def test_build_reports_an_invalid_scenario_file(capsys, monkeypatch, tmp_path: Path) -> None:
    from tools.vice_testdata import scenario

    (tmp_path / "kaputt.toml").write_text('description = "ohne Größe"\n', encoding="utf-8")
    load_all = scenario.load_all
    monkeypatch.setattr(scenario, "load_all", lambda: load_all(tmp_path))
    assert main(["build", "--all"]) == EXIT_USAGE
    assert "FEHLER: ungültige Szenariodatei: kaputt.toml" in capsys.readouterr().err


@needs_tomllib
def test_build_reports_invalid_settings(capsys, monkeypatch) -> None:
    from tools.vice_testdata import config

    def broken():
        raise config.SettingsError("vice.x64sc ist kein Text")

    monkeypatch.setattr(config, "load_settings", broken)
    assert main(["build", "leer"]) == EXIT_USAGE
    assert "FEHLER: Einstellungen: vice.x64sc ist kein Text" in capsys.readouterr().err


@needs_tomllib
def test_build_lists_every_missing_prerequisite(capsys, monkeypatch, tmp_path: Path) -> None:
    from tools.vice_testdata import config

    problems = [config.Problem("VICE (x64sc)", None, "VICE installieren."),
                config.Problem("HD-System-Disk", tmp_path / "hd.d64", "Pfad eintragen.")]
    monkeypatch.setattr(config, "load_settings", lambda: _FakeSettings(tmp_path))
    monkeypatch.setattr(config, "check_prerequisites", lambda settings: problems)
    assert main(["build", "leer"]) == EXIT_USAGE
    err = capsys.readouterr().err.splitlines()
    assert err == [f"FEHLER: {problem}" for problem in problems]
    assert not (tmp_path / "work").exists(), "ohne Voraussetzungen wird nichts angelegt"


def test_build_needs_python_3_11(capsys, monkeypatch) -> None:
    monkeypatch.setattr(sys, "version_info", (3, 10, 12, "final", 0))
    assert main(["build", "leer"]) == EXIT_USAGE
    assert "build braucht Python ≥ 3.11" in capsys.readouterr().err


# --- build: run with stand-ins -----------------------------------------------------

@dataclass
class _FakeSettings:
    workdir: Path

    @property
    def diag_dir(self) -> Path:
        return self.workdir / "diag"

    @property
    def real_dir(self) -> Path:
        return self.workdir / "real"

    def make_dirs(self) -> None:
        self.diag_dir.mkdir(parents=True, exist_ok=True)
        self.real_dir.mkdir(parents=True, exist_ok=True)


class _FakeXServer:
    instances: list[_FakeXServer] = []

    def __init__(self, settings) -> None:
        self.settings = settings
        self.open = False
        _FakeXServer.instances.append(self)

    def __enter__(self) -> _FakeXServer:
        self.open = True
        return self

    def __exit__(self, *exc) -> None:
        self.open = False


@pytest.fixture
def fake_build(monkeypatch, tmp_path: Path):
    """Replace settings, X server and ``build_scenario``; ``outcomes`` sets the result per scenario."""
    from tools.vice_testdata import build, config, xdisplay

    settings = _FakeSettings(tmp_path / "work")
    calls: list[tuple[str, Path]] = []
    outcomes: dict[str, object] = {}
    _FakeXServer.instances = []

    def build_scenario(settings_arg, scenario, xserver, diag):
        assert settings_arg is settings and xserver.open
        calls.append((scenario.name, diag))
        outcome = outcomes.get(scenario.name, build.OK)
        if isinstance(outcome, BaseException):
            raise outcome
        if outcome == build.OK:
            (settings.real_dir / f"{scenario.name}.dhd.xz").write_bytes(bytes(3 * 1024))
        message = "HD-Tools hängt" if outcome == build.FAILED else ""
        return build.BuildResult(scenario.name, outcome, message, diag)

    monkeypatch.setattr(config, "load_settings", lambda: settings)
    monkeypatch.setattr(config, "check_prerequisites", lambda settings_arg: [])
    monkeypatch.setattr(xdisplay, "XServer", _FakeXServer)
    monkeypatch.setattr(build, "build_scenario", build_scenario)
    return settings, calls, outcomes


@needs_tomllib
def test_build_runs_the_named_scenarios_in_order(capsys, fake_build) -> None:
    settings, calls, outcomes = fake_build
    from tools.vice_testdata.build import UNCHANGED

    outcomes["leer"] = UNCHANGED
    assert main(["build", "alle_typen", "leer"]) == EXIT_OK
    assert [name for name, _diag in calls] == ["alle_typen", "leer"]
    assert len(_FakeXServer.instances) == 1, "ein X-Server für alle Szenarien"
    for name, diag in calls:
        assert diag.parent == settings.diag_dir
        assert diag.name.endswith(f"-{name}") and len(diag.name) == len("20261217-120000-") + len(name)
    out = capsys.readouterr().out.splitlines()
    assert "OK alle_typen: alle_typen.dhd.xz (3 KB), alle_typen.expected.json" in out
    assert "UNVERÄNDERT leer" in out


@needs_tomllib
def test_build_all_runs_every_scenario(fake_build) -> None:
    from tools.vice_testdata.scenario import load_all

    _settings, calls, _outcomes = fake_build
    assert main(["build", "--all"]) == EXIT_OK
    assert [name for name, _diag in calls] == list(load_all())


@needs_tomllib
def test_build_uses_the_given_diagnosis_folder(fake_build, tmp_path: Path) -> None:
    _settings, calls, _outcomes = fake_build
    assert main(["build", "leer", "--diag", str(tmp_path / "d")]) == EXIT_OK
    assert calls == [("leer", tmp_path / "d" / "leer")]


@needs_tomllib
def test_failed_scenario_does_not_stop_the_others(capsys, fake_build) -> None:
    from tools.vice_testdata.build import FAILED

    _settings, calls, outcomes = fake_build
    outcomes["alle_typen"] = FAILED
    assert main(["build", "alle_typen", "leer"]) == EXIT_FAILED
    assert [name for name, _diag in calls] == ["alle_typen", "leer"]
    captured = capsys.readouterr()
    assert f"FEHLER alle_typen: HD-Tools hängt; Diagnose: {calls[0][1]}" in captured.err
    assert "OK leer: leer.dhd.xz (3 KB), leer.expected.json" in captured.out


@needs_tomllib
def test_interrupted_build_ends_with_130(capsys, fake_build) -> None:
    _settings, calls, outcomes = fake_build
    outcomes["alle_typen"] = KeyboardInterrupt()
    assert main(["build", "alle_typen", "leer"]) == EXIT_INTERRUPTED
    assert [name for name, _diag in calls] == ["alle_typen"]
    assert not _FakeXServer.instances[0].open, "X-Server wird auch beim Abbruch beendet"
    assert "Abgebrochen" in capsys.readouterr().err


# --- scrub -----------------------------------------------------------------------

def test_scrub_writes_the_set_and_prints_the_report(capsys, tmp_path: Path, real_set_copy) -> None:
    source = real_set_copy("luns_grenze")
    target = tmp_path / "out"
    assert main(["scrub", str(source), str(target), "--xz"]) == EXIT_OK
    names = {path.name for path in target.iterdir()}
    assert {"luns_grenze.dhd", "luns_grenze.s01", "luns_grenze.s10", "luns_grenze.dhd.xz"} <= names
    out = capsys.readouterr().out
    assert "luns_grenze.dhd" in out and "luns_grenze.s10" in out


def test_scrub_refuses_to_overwrite_without_force(capsys, tmp_path: Path, real_set_copy) -> None:
    source = real_set_copy("luns_grenze")
    target = tmp_path / "out"
    assert main(["scrub", str(source), str(target)]) == EXIT_OK
    capsys.readouterr()
    before = (target / "luns_grenze.dhd").stat().st_mtime_ns
    assert main(["scrub", str(source), str(target)]) == EXIT_USAGE
    assert capsys.readouterr().err.startswith("FEHLER: ")
    assert (target / "luns_grenze.dhd").stat().st_mtime_ns == before
    assert main(["scrub", str(source), str(target), "--force"]) == EXIT_OK


def test_scrub_of_a_missing_file_is_a_usage_error(capsys, tmp_path: Path) -> None:
    assert main(["scrub", str(tmp_path / "fehlt.dhd"), str(tmp_path / "out")]) == EXIT_USAGE
    assert capsys.readouterr().err.startswith("FEHLER: ")


def test_exit_codes_follow_the_contract() -> None:
    """contracts/cli.md: 0 success, 1 scenario failed, 2 call/prerequisite, 130 aborted."""
    assert (cli.EXIT_OK, cli.EXIT_FAILED, cli.EXIT_USAGE, cli.EXIT_INTERRUPTED) == (0, 1, 2, 130)
