"""The command for all checks (``python -m tools.check``)."""

from __future__ import annotations

import sys

from tools import check


def _run_with(codes: dict[str, int]):
    """Stand-in for the subprocess: exit code per tool, commands are recorded."""
    calls: list[list[str]] = []

    def run(command: list[str]) -> int:
        calls.append(command)
        return codes.get(command[2], 0)

    return run, calls


def test_all_three_checks_run_with_the_same_python() -> None:
    run, calls = _run_with({})
    lines: list[str] = []
    assert check.run_checks(run=run, out=lines.append) == 0
    assert [command[:3] for command in calls] == [
        [sys.executable, "-m", "ruff"],
        [sys.executable, "-m", "mypy"],
        [sys.executable, "-m", "pytest"],
    ]
    assert calls[0][3:] == ["check", "."]
    summary = lines[lines.index("=== Ergebnis ===") + 1:]
    assert [line.split()[:2] for line in summary] == [["ruff", "OK"], ["mypy", "OK"], ["pytest", "OK"]]


def test_a_failing_check_does_not_stop_the_others() -> None:
    run, calls = _run_with({"ruff": 1})
    lines: list[str] = []
    assert check.run_checks(run=run, out=lines.append) == 1
    assert len(calls) == 3
    summary = lines[lines.index("=== Ergebnis ===") + 1:]
    assert [line.split()[:2] for line in summary] == [["ruff", "FEHLER"], ["mypy", "OK"], ["pytest", "OK"]]


def test_further_arguments_go_to_pytest() -> None:
    run, calls = _run_with({})
    check.run_checks(["-x", "tests/test_disk_set.py"], run=run, out=lambda line: None)
    assert calls[2][3:] == ["-q", "-x", "tests/test_disk_set.py"]
    assert calls[1][3:] == []


def test_main_returns_the_exit_code(monkeypatch) -> None:
    monkeypatch.setattr(check, "run_checks", lambda args: 1 if "-x" in args else 0)
    assert check.main(["-x"]) == 1
    assert check.main([]) == 0


# --- complexity limit (Spec 031, research R8) ---------------------------------------

REPO = __import__("pathlib").Path(__file__).resolve().parent.parent


def _function_with_complexity(complexity: int) -> str:
    """A function whose McCabe complexity is exactly ``complexity`` (one branch per ``if``)."""
    branches = "".join(f"    if x == {n}:\n        return {n}\n" for n in range(1, complexity))
    return f"def f(x: int) -> int:\n{branches}    return 0\n"


def _complexity_findings(source: str, filename: str) -> list[str]:
    """ruff with the project configuration on ``source`` as if it were ``filename`` in the project."""
    import subprocess

    result = subprocess.run(
        [sys.executable, "-m", "ruff", "check", "--output-format", "concise", "--stdin-filename", filename, "-"],
        input=source, capture_output=True, encoding="utf-8", errors="replace", cwd=REPO, check=False,
    )
    return [line for line in result.stdout.splitlines() if "C901" in line]


def test_complexity_above_15_is_reported() -> None:
    assert _complexity_findings(_function_with_complexity(16), "src/cmd_partitionscout/probe.py")


def test_complexity_15_is_allowed() -> None:
    assert _complexity_findings(_function_with_complexity(15), "src/cmd_partitionscout/probe.py") == []


def test_petspeed_decompiler_is_excepted_from_the_limit() -> None:
    assert _complexity_findings(_function_with_complexity(16), "tools/petspeed_decompiler/probe.py") == []
