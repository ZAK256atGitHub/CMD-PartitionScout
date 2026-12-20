"""Run all checks of the project: linter, type check and tests.

Call from the project folder::

    python -m tools.check [pytest arguments]

All three checks always run, so one call shows every problem. The exit code
is 0 only if all of them pass. Further arguments go to pytest, for example
``-x`` or ``tests/test_disk_set.py``.
"""

from __future__ import annotations

import subprocess
import sys
import time
from collections.abc import Callable, Sequence
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent


def checks(pytest_args: Sequence[str] = ()) -> list[tuple[str, list[str]]]:
    """Name and command of every check, in the order they run."""
    python = sys.executable
    return [
        ("ruff", [python, "-m", "ruff", "check", "."]),
        ("mypy", [python, "-m", "mypy"]),
        ("pytest", [python, "-m", "pytest", "-q", *pytest_args]),
    ]


def run_checks(
    pytest_args: Sequence[str] = (),
    run: Callable[[list[str]], int] | None = None,
    out: Callable[[str], None] = print,
) -> int:
    """Run every check and print a summary; return the exit code."""
    if run is None:
        def run(command: list[str]) -> int:
            return subprocess.run(command, cwd=PROJECT_DIR).returncode

    results: list[tuple[str, bool, float]] = []
    for name, command in checks(pytest_args):
        out(f"=== {name} ===")
        started = time.monotonic()
        passed = run(command) == 0
        results.append((name, passed, time.monotonic() - started))

    out("=== Ergebnis ===")
    for name, passed, seconds in results:
        out(f"{name:<7} {'OK' if passed else 'FEHLER':<7} {seconds:.1f} s")
    return 0 if all(passed for _, passed, _ in results) else 1


def main(argv: Sequence[str] | None = None) -> int:
    return run_checks(sys.argv[1:] if argv is None else argv)


if __name__ == "__main__":
    sys.exit(main())
