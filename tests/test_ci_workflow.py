"""The CI workflow runs the same commands as the README (Spec 035, research R6).

The workflow file is checked as text, line by line, so no YAML package is
needed; it follows the fixed layout of specs/035-ci-pruefungen/contracts/workflow.md.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from tools import ci_annotation

PROJECT_DIR = Path(__file__).resolve().parent.parent
WORKFLOW = PROJECT_DIR / ".github" / "workflows" / "check.yml"


def _workflow_lines() -> list[str]:
    return WORKFLOW.read_text(encoding="utf-8").splitlines()


def _job_lines(job: str) -> list[str]:
    """The lines of one job below ``jobs:``."""
    lines = _workflow_lines()
    start = lines.index(f"  {job}:", lines.index("jobs:"))
    result = []
    for line in lines[start + 1:]:
        if re.match(r"  \S", line) and not line.startswith("  #"):
            break
        result.append(line)
    return result


def _run_commands(job: str = "check") -> list[str]:
    """The commands of all single-line `run:` steps of a job."""
    commands = []
    for line in _job_lines(job):
        match = re.match(r"\s*(?:- )?run:\s*(.+?)\s*$", line)
        if match:
            commands.append(match.group(1))
    return commands


def _readme_commands(readme: str, heading: str) -> list[str]:
    """Commands of the first bash block below the given heading, without comments."""
    text = (PROJECT_DIR / readme).read_text(encoding="utf-8")
    section = text.split(f"\n{heading}\n", 1)[1]
    block = section.split("```bash\n", 1)[1].split("```", 1)[0]
    return [line.split("#", 1)[0].strip() for line in block.splitlines() if line.strip()]


@pytest.mark.parametrize(("readme", "heading"), [
    ("README.md", "## Development"),
    ("README.de.md", "## Entwicklung"),
])
def test_workflow_runs_the_development_commands_of_the_readme(readme: str, heading: str) -> None:
    commands = _readme_commands(readme, heading)
    assert commands, f"kein Befehl unter {heading} in {readme}"
    for command in commands:
        assert command in _run_commands(), f"{command!r} aus {readme} fehlt im Workflow"


def test_install_uses_the_lock_file_and_checks_run_without_arguments() -> None:
    commands = _run_commands()
    assert 'python -m pip install -e ".[dev]" -c requirements-lock.txt' in commands
    assert [c for c in commands if "tools.check" in c] == ["python -m tools.check"]


def test_python_version_is_the_one_of_the_lock_file() -> None:
    header = (PROJECT_DIR / "requirements-lock.txt").read_text(encoding="utf-8")
    lock_version = re.search(r"Created with Python (\d+\.\d+)", header)
    assert lock_version, "Kopf von requirements-lock.txt nennt keine Python-Version"
    versions = re.findall(r'python-version:\s*"([^"]+)"', WORKFLOW.read_text(encoding="utf-8"))
    assert versions == [lock_version.group(1)] * 3   # Linux, Windows and macOS


def test_triggers_are_only_push_to_master_and_manual_start() -> None:
    lines = _workflow_lines()
    on_index = lines.index("on:")
    triggers = []
    for line in lines[on_index + 1:]:
        if line and not line.startswith(" "):
            break
        if re.match(r"  \S", line):
            triggers.append(line.strip().rstrip(":"))
    assert triggers == ["push", "workflow_dispatch"]
    text = WORKFLOW.read_text(encoding="utf-8")
    assert "branches: [master]" in text
    for forbidden in ("pull_request", "schedule", "tags:"):
        assert forbidden not in text, f"unerwarteter Auslöser {forbidden}"


def test_workflow_only_reads_and_uses_no_secrets() -> None:
    lines = _workflow_lines()
    assert "permissions:" in lines, "Rechte fehlen auf oberster Ebene"
    assert lines[lines.index("permissions:") + 1].strip() == "contents: read"
    assert "secrets." not in WORKFLOW.read_text(encoding="utf-8")


def test_qt_runs_without_a_display() -> None:
    for job in ("check", "check_windows", "check_macos"):
        assert "      QT_QPA_PLATFORM: offscreen" in _job_lines(job), job


# --- Tests on Windows (Spec 040, contracts/release-workflow.md) ------------------

def test_jobs_are_linux_windows_and_macos() -> None:
    lines = _workflow_lines()
    jobs = [line.strip().rstrip(":") for line in lines[lines.index("jobs:") + 1:] if re.match(r"  [a-z_]+:$", line)]
    assert jobs == ["check", "check_windows", "check_macos"]
    windows = _job_lines("check_windows")
    assert "    runs-on: windows-2025" in windows
    assert "          architecture: x64" in windows
    assert "    timeout-minutes: 45" in windows


def test_windows_installs_like_linux_and_runs_only_the_tests() -> None:
    commands = _run_commands("check_windows")
    installs = [c for c in _run_commands("check") if "pip install" in c]
    assert commands[:len(installs)] == installs
    text = "\n".join(_job_lines("check_windows"))
    assert "python -m pytest -q -rs" in text and "tools.check" not in text


def test_windows_names_a_hanging_test_and_shows_the_log() -> None:
    text = "\n".join(_job_lines("check_windows"))
    assert "faulthandler_timeout=180" in text and "faulthandler_exit_on_timeout=true" in text
    assert "for file in tests/test_*.py; do" in text and 'exit "$status"' in text
    assert "        if: failure()\n        run: python -m tools.ci_annotation pytest.log" in text


def test_annotations_are_escaped_and_hold_the_end_of_the_log() -> None:
    lines = ci_annotation.error_commands("50% fertig\r\nFAILED a\n", "pytest.log")
    assert lines == ["::error title=pytest.log 1/1::50%25 fertig%0AFAILED a"]
    lines = ci_annotation.error_commands("x" * 1_000_000 + "ENDE", "pytest.log")
    assert len(lines) == ci_annotation.MAX_PARTS and lines[-1].endswith("xENDE")
    assert all(len(line) <= ci_annotation.PART_CHARS + 100 for line in lines)


def test_only_failed_files_are_shown() -> None:
    text = "== tests/test_a.py\n1 passed\n== tests/test_b.py\nE  boom\n== failed (1): tests/test_b.py\n== tests/test_c.py\n1 passed\n"
    assert ci_annotation.error_commands(text, "x") == [
        "::error title=x 1/1::== tests/test_b.py%0AE  boom%0A== failed (1): tests/test_b.py"]


def test_progress_lines_are_left_out_of_the_annotation() -> None:
    text = "== a\n....s.F.. [ 10%]\nFAILED a\n"
    assert ci_annotation.error_commands(text, "x") == ["::error title=x 1/1::== a%0AFAILED a"]


def test_windows_does_not_hide_missing_encodings() -> None:
    windows = _job_lines("check_windows")
    assert "      PYTHONIOENCODING: utf-8" in windows
    assert not any("PYTHONUTF8" in line for line in windows)


def test_macos_runs_the_windows_steps_on_both_kinds_of_mac() -> None:
    """Spec 042 FR-010; the comments and the source of the architecture differ."""
    macos = "\n".join(_job_lines("check_macos"))
    assert re.findall(r"- arch: (\S+)\n\s+runs-on: (\S+)", macos) == [("arm64", "macos-15"), ("x64", "macos-15-intel")]
    assert "fail-fast: false" in macos and "timeout-minutes: 45" in macos
    assert "architecture: ${{ matrix.arch }}" in macos

    def steps(job: str) -> list[str]:
        lines = _job_lines(job)
        return [line for line in lines[lines.index("    steps:"):]
                if line.strip() and not line.strip().startswith(("#", "architecture:"))]

    assert steps("check_macos") == steps("check_windows")
