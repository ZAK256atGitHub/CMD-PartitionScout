"""The command for mutation tests (``python -m tools.mutation``, Spec 030).

Contract: specs/030-mutationstests-code/contracts/mutation-command.md. The
tests replace the mutmut run and write result files of their own.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

from tools import check, mutation

MODULES = ["partition_table", "disk_set", "dev_block"]


def _project(tmp_path: Path, results: dict[str, dict[str, int | None]], sources: dict[str, str] | None = None) -> Path:
    """A project folder with pyproject.toml, module sources and mutmut result files."""
    only = ",\n".join(f'    "src/cmd_partitionscout/{name}.py"' for name in MODULES)
    (tmp_path / "pyproject.toml").write_text(f"[tool.mutmut]\nonly_mutate = [\n{only},\n]\n", encoding="utf-8")
    src = tmp_path / "src" / "cmd_partitionscout"
    src.mkdir(parents=True)
    for name in MODULES:
        (src / f"{name}.py").write_text((sources or {}).get(name, "x = 1\n"), encoding="utf-8")
    meta_dir = tmp_path / "mutants" / "src" / "cmd_partitionscout"
    meta_dir.mkdir(parents=True)
    for name, codes in results.items():
        (meta_dir / f"{name}.py.meta").write_text(json.dumps({"exit_code_by_key": codes}), encoding="utf-8")
    return tmp_path


def _key(module: str, number: int) -> str:
    return f"cmd_partitionscout.{module}.x_f__mutmut_{number}"


def _run(project: Path, code: int = 0, patterns: list[str] = ()) -> tuple[int, list[str], list[list[str]]]:
    calls: list[list[str]] = []
    lines: list[str] = []

    def run(command: list[str]) -> int:
        calls.append(command)
        return code

    result = mutation.run_mutation(patterns, run=run, out=lines.append, project_dir=project)
    return result, lines, calls


def _table(lines: list[str]) -> dict[str, list[int]]:
    start = lines.index("=== Ergebnis ===") + 2
    rows = {}
    for line in lines[start:start + len(MODULES) + 1]:
        name, *numbers = line.split()
        rows[name] = [int(n) for n in numbers]
    return rows


# --- status and rating (data-model.md "Status und Wertung") -----------------

@pytest.mark.parametrize(("status", "column", "success"), [
    ("killed", "getötet", True),
    ("caught by type check", "getötet", True),
    ("timeout", "Zeit", True),
    ("survived", "überlebt", False),
    ("no tests", "ohne Test", False),
    ("suspicious", "verdächtig", False),
    ("segfault", "verdächtig", False),
    ("not checked", "ungeprüft", False),
    ("skipped", "ungeprüft", False),
    ("check was interrupted by user", "ungeprüft", False),
])
def test_every_status_has_a_column_and_a_rating(status: str, column: str, success: bool) -> None:
    assert mutation.column_of(status) == column
    assert (column in mutation.SUCCESS_COLUMNS) is success


def test_exit_codes_are_mapped_with_the_table_of_mutmut() -> None:
    from mutmut.stats import status_by_exit_code

    for code, status in [(1, "killed"), (0, "survived"), (36, "timeout"), (33, "no tests"), (None, "not checked")]:
        assert status_by_exit_code[code] == status
        assert mutation.column_of_exit_code(code) == mutation.column_of(status)


# --- summary -------------------------------------------------------------------

def test_counts_per_module_and_exit_code_zero_when_all_are_killed(tmp_path: Path) -> None:
    project = _project(tmp_path, {
        "partition_table": {_key("partition_table", 1): 1, _key("partition_table", 2): 36},
        "disk_set": {_key("disk_set", 1): 1},
        "dev_block": {_key("dev_block", 1): 1, _key("dev_block", 2): 1},
    })
    result, lines, _calls = _run(project)
    assert result == 0
    header = lines[lines.index("=== Ergebnis ===") + 1].split()
    assert header == ["Modul", "getötet", "Zeit", "überlebt", "ohne", "Test", "verdächtig", "ungeprüft", "ausgenommen"]
    assert _table(lines) == {
        "partition_table": [1, 1, 0, 0, 0, 0, 0],
        "disk_set": [1, 0, 0, 0, 0, 0, 0],
        "dev_block": [2, 0, 0, 0, 0, 0, 0],
        "zusammen": [4, 1, 0, 0, 0, 0, 0],
    }
    assert "=== Nicht getötet ===" not in lines


def test_survivors_are_listed_and_give_exit_code_one(tmp_path: Path) -> None:
    project = _project(tmp_path, {
        "partition_table": {_key("partition_table", 1): 0},
        "disk_set": {_key("disk_set", 1): 33, _key("disk_set", 2): 35},
        "dev_block": {_key("dev_block", 1): None, _key("dev_block", 2): -11},
    })
    result, lines, _calls = _run(project)
    assert result == 1
    assert _table(lines)["zusammen"] == [0, 0, 1, 1, 2, 1, 0]
    listed = lines[lines.index("=== Nicht getötet ===") + 1:]
    assert listed[:5] == [
        f"überlebt   {_key('partition_table', 1)}",
        f"ohne Test  {_key('disk_set', 1)}",
        f"verdächtig {_key('disk_set', 2)}",
        f"ungeprüft  {_key('dev_block', 1)}",
        f"verdächtig {_key('dev_block', 2)}",
    ]
    assert "mutmut show" in listed[-1]


def test_mutants_without_tests_get_a_hint_on_the_stale_test_mapping(tmp_path: Path) -> None:
    """Spec 031 research R1: after new functions mutmut keeps an old test mapping."""
    project = _project(tmp_path, {"disk_set": {_key("disk_set", 1): 33, _key("disk_set", 2): 1}})
    _result, lines, _calls = _run(project)
    assert mutation.NO_TESTS_HINT in lines
    assert "mutants/" in mutation.NO_TESTS_HINT
    assert lines[-1].startswith("Anzeigen mit:")


def test_no_hint_without_mutants_without_tests(tmp_path: Path) -> None:
    project = _project(tmp_path, {"disk_set": {_key("disk_set", 1): 0}})
    _result, lines, _calls = _run(project)
    assert mutation.NO_TESTS_HINT not in lines


def test_a_module_without_result_file_shows_zeros(tmp_path: Path) -> None:
    project = _project(tmp_path, {"disk_set": {_key("disk_set", 1): 1}})
    result, lines, _calls = _run(project)
    assert result == 0
    assert _table(lines)["dev_block"] == [0] * 7


def test_exclusions_are_counted_per_module(tmp_path: Path) -> None:
    sources = {
        "disk_set": "a = 1  # pragma: no mutate (equivalent: never read)\nb = 2\n"
                    "c = 3  # pragma: no mutate (equivalent: same result)\n",
    }
    project = _project(tmp_path, {"disk_set": {_key("disk_set", 1): 1}}, sources)
    _result, lines, _calls = _run(project)
    assert _table(lines)["disk_set"][-1] == 2
    assert _table(lines)["zusammen"][-1] == 2


def test_with_patterns_only_the_selected_mutants_count(tmp_path: Path) -> None:
    project = _project(tmp_path, {
        "partition_table": {_key("partition_table", 1): 1, _key("partition_table", 2): 1},
        "disk_set": {_key("disk_set", 1): None},
        "dev_block": {_key("dev_block", 1): 0},
    })
    result, lines, _calls = _run(project, patterns=["cmd_partitionscout.partition_table*"])
    assert result == 0
    assert _table(lines)["partition_table"][:6] == [2, 0, 0, 0, 0, 0]
    assert _table(lines)["disk_set"][:6] == [0] * 6
    assert _table(lines)["zusammen"][:6] == [2, 0, 0, 0, 0, 0]


def test_several_patterns_select_the_union(tmp_path: Path) -> None:
    project = _project(tmp_path, {
        "partition_table": {_key("partition_table", 1): 1},
        "disk_set": {_key("disk_set", 1): 0},
        "dev_block": {_key("dev_block", 1): None},
    })
    result, lines, _calls = _run(project, patterns=[_key("partition_table", 1), "cmd_partitionscout.disk_set*"])
    assert result == 1
    assert _table(lines)["zusammen"][:6] == [1, 0, 1, 0, 0, 0]
    assert lines[lines.index("=== Nicht getötet ===") + 1] == f"überlebt   {_key('disk_set', 1)}"


# --- the mutmut call -------------------------------------------------------------

def test_mutmut_runs_with_the_same_python_and_gets_the_patterns(tmp_path: Path) -> None:
    project = _project(tmp_path, {})
    _result, _lines, calls = _run(project, patterns=["cmd_partitionscout.dev_block*"])
    assert calls == [[sys.executable, "-m", "mutmut", "run", "cmd_partitionscout.dev_block*"]]


def test_an_aborted_mutmut_run_gives_its_code_and_no_summary(tmp_path: Path) -> None:
    project = _project(tmp_path, {"disk_set": {_key("disk_set", 1): 0}})
    result, lines, _calls = _run(project, code=4)
    assert result == 4
    assert lines == ["mutmut ist abgebrochen (Exit-Code 4)."]


def test_main_passes_the_patterns(monkeypatch) -> None:
    seen: list[list[str]] = []
    monkeypatch.setattr(mutation, "run_mutation", lambda patterns: seen.append(list(patterns)) or 1)
    assert mutation.main(["a*", "b"]) == 1
    assert seen == [["a*", "b"]]


def test_the_check_command_does_not_run_mutmut() -> None:
    """FR-003: python -m tools.check stays quick."""
    assert all("mutmut" not in command for _name, command in check.checks())


# --- exclusions (US3, data-model.md "Ausnahme") ----------------------------------

@pytest.mark.parametrize(("line", "valid"), [
    ("x = 1  # pragma: no mutate (equivalent: the value is never read)", True),
    ("x = 1  # pragma: no mutate", False),
    ("x = 1  # pragma: no mutate (equivalent: )", False),
    ("x = 1  # pragma: no mutate (equivalent:)", False),
    ("if x:  # pragma: no mutate block", False),
    ("# pragma: no mutate start", False),
    ("# pragma: no mutate end", False),
    ("x = 1  # pragma: no mutate: block (equivalent: x)", False),
])
def test_an_exclusion_needs_the_line_form_with_a_reason(line: str, valid: bool) -> None:
    assert mutation.is_exclusion(line)
    assert mutation.exclusion_is_valid(line) is valid


def test_other_comments_are_no_exclusions() -> None:
    assert not mutation.is_exclusion("x = 1  # no mutation here")
    assert not mutation.is_exclusion("x = 1  # pragma: no cover")


def test_every_exclusion_in_the_mutated_modules_has_a_reason() -> None:
    """FR-007: each exclusion in the modules of [tool.mutmut] only_mutate is justified."""
    problems = []
    paths = mutation.mutated_paths(mutation.PROJECT_DIR)
    assert [path.name for path in paths] == ["partition_table.py", "disk_set.py", "dev_block.py"]
    for path in paths:
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if mutation.is_exclusion(line) and not mutation.exclusion_is_valid(line):
                problems.append(f"{path.name}:{number}: {line.strip()}")
    assert not problems, "Ausnahme ohne Begründung (# pragma: no mutate (equivalent: …)):\n" + "\n".join(problems)
