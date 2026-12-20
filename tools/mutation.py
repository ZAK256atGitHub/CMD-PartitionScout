"""Run the mutation tests of the project and summarise them per module (Spec 030).

Call from the project folder::

    python -m tools.mutation [PATTERN ...]

Starts ``mutmut run`` with the same Python environment; patterns such as
``"cmd_partitionscout.dev_block*"`` go to mutmut unchanged. The modules, the
work folder and the tests that mutmut leaves out are configured in
``[tool.mutmut]`` in pyproject.toml. Afterwards the results of mutmut are read
and printed per module, together with the number of exclusions
(``# pragma: no mutate (equivalent: ...)``). The exit code is 0 only if every
mutant was killed or timed out. Contract:
specs/030-mutationstests-code/contracts/mutation-command.md.
"""

from __future__ import annotations

import fnmatch
import json
import re
import subprocess
import sys
from collections import Counter
from collections.abc import Callable, Sequence
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent

COLUMNS = ("getötet", "Zeit", "überlebt", "ohne Test", "verdächtig", "ungeprüft")
SUCCESS_COLUMNS = frozenset({"getötet", "Zeit"})

_COLUMN_BY_STATUS = {
    "killed": "getötet",
    "caught by type check": "getötet",
    "timeout": "Zeit",
    "survived": "überlebt",
    "no tests": "ohne Test",
    "not checked": "ungeprüft",
    "skipped": "ungeprüft",
    "check was interrupted by user": "ungeprüft",
}

# Spec 031 (research R1): mutmut collects the test mapping again only for
# changed tests, so new or renamed functions have no tests until mutants/ is removed.
NO_TESTS_HINT = ("Mutanten ohne Test: Nach neuen oder umbenannten Funktionen ist die Testzuordnung "
                 "von mutmut veraltet. Ordner mutants/ löschen und neu starten.")

# The same test mutmut uses to recognise a pragma (pragma_handling.py).
_VALID_EXCLUSION = re.compile(r"# pragma: no mutate \(equivalent: *[^)\s][^)]*\)\s*$")


def column_of(status: str) -> str:
    """Column of the summary for a status of mutmut; unknown ones are suspicious."""
    return _COLUMN_BY_STATUS.get(status, "verdächtig")


def column_of_exit_code(code: int | None) -> str:
    from mutmut.stats import status_by_exit_code

    return column_of(status_by_exit_code[code])


def is_exclusion(line: str) -> bool:
    return "# pragma:" in line and "no mutate" in line


def exclusion_is_valid(line: str) -> bool:
    """Only the form for a single line with a non-empty reason is allowed."""
    return bool(_VALID_EXCLUSION.search(line))


def _load_toml(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    if sys.version_info >= (3, 11):
        import tomllib

        return tomllib.loads(text)
    import toml  # mutmut depends on it below Python 3.11

    return toml.loads(text)


def mutated_paths(project_dir: Path) -> list[Path]:
    """The modules of ``[tool.mutmut] only_mutate``, in the configured order."""
    config = _load_toml(project_dir / "pyproject.toml")["tool"]["mutmut"]
    return [project_dir / entry for entry in config["only_mutate"]]


def _module_name(path: Path) -> str:
    return path.name.removesuffix(".meta").removesuffix(".py")


def _exclusions(path: Path) -> int:
    return sum(1 for line in path.read_text(encoding="utf-8").splitlines() if is_exclusion(line))


def _results(project_dir: Path) -> dict[str, dict[str, int | None]]:
    """Exit code per mutant name, per module, from the result files of mutmut."""
    results: dict[str, dict[str, int | None]] = {}
    for meta in sorted((project_dir / "mutants" / "src").rglob("*.py.meta")):
        data = json.loads(meta.read_text(encoding="utf-8"))
        results[_module_name(meta)] = data.get("exit_code_by_key", {})
    return results


def _selected(mutant: str, patterns: Sequence[str]) -> bool:
    """Whether ``mutmut run`` checks the mutant for these patterns (no pattern: all)."""
    return not patterns or any(fnmatch.fnmatch(mutant, pattern) for pattern in patterns)


def summarise(
    project_dir: Path, out: Callable[[str], None] = print, patterns: Sequence[str] = ()
) -> int:
    """Print the table per module and the mutants that were not killed; return the exit code.

    With patterns only the mutants they select are counted, so that a run for
    one module is not failed by the unchecked mutants of the others.
    """
    paths = mutated_paths(project_dir)
    results = _results(project_dir)
    rows: list[tuple[str, Counter[str], int]] = []
    failed: list[tuple[str, str]] = []
    for path in paths:
        name = _module_name(path)
        counts: Counter[str] = Counter()
        for mutant, code in results.get(name, {}).items():
            if not _selected(mutant, patterns):
                continue
            column = column_of_exit_code(code)
            counts[column] += 1
            if column not in SUCCESS_COLUMNS:
                failed.append((column, mutant))
        rows.append((name, counts, _exclusions(path)))
    total: Counter[str] = Counter()
    for _name, counts, _excluded in rows:
        total.update(counts)
    rows.append(("zusammen", total, sum(excluded for _name, _counts, excluded in rows)))

    out("=== Ergebnis ===")
    out(f"{'Modul':<16}" + "".join(f"{column:>11}" for column in COLUMNS) + f"{'ausgenommen':>13}")
    for name, counts, excluded in rows:
        out(f"{name:<16}" + "".join(f"{counts[column]:>11}" for column in COLUMNS) + f"{excluded:>13}")
    if not failed:
        return 0
    out("=== Nicht getötet ===")
    for column, mutant in failed:
        out(f"{column:<10} {mutant}")
    if any(column == "ohne Test" for column, _mutant in failed):
        out(NO_TESTS_HINT)
    out("Anzeigen mit: mutmut show <Name>   Übersicht: mutmut browse")
    return 1


def run_mutation(
    patterns: Sequence[str] = (),
    run: Callable[[list[str]], int] | None = None,
    out: Callable[[str], None] = print,
    project_dir: Path = PROJECT_DIR,
) -> int:
    """Run mutmut, then print the summary; return the exit code."""
    if run is None:
        def run(command: list[str]) -> int:
            return subprocess.run(command, cwd=project_dir).returncode

    code = run([sys.executable, "-m", "mutmut", "run", *patterns])
    if code != 0:
        out(f"mutmut ist abgebrochen (Exit-Code {code}).")
        return code
    return summarise(project_dir, out, patterns)


def main(argv: Sequence[str] | None = None) -> int:
    return run_mutation(sys.argv[1:] if argv is None else argv)


if __name__ == "__main__":
    sys.exit(main())
