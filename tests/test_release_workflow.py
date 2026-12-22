"""The release workflow keeps its promises (Spec 038, T008; contracts/release-workflow.md).

Checked as text like tests/test_ci_workflow.py, so no YAML package is needed;
the file follows the fixed layout of the contract (two-space indentation,
jobs as ``  name:`` below ``jobs:``).
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from tools.publish import versioning

PROJECT_DIR = Path(__file__).resolve().parent.parent
WORKFLOW = PROJECT_DIR / ".github" / "workflows" / "release.yml"
CHECK_WORKFLOW = PROJECT_DIR / ".github" / "workflows" / "check.yml"


def _text() -> str:
    return WORKFLOW.read_text(encoding="utf-8")


def _head() -> str:
    """Everything before ``jobs:``."""
    return _text().split("\njobs:\n", 1)[0]


def _jobs() -> dict[str, str]:
    body = _text().split("\njobs:\n", 1)[1]
    parts = re.split(r"^  ([a-z_]+):\n", body, flags=re.MULTILINE)
    return {parts[i]: parts[i + 1] for i in range(1, len(parts), 2)}


def _run_commands(text: str) -> list[str]:
    return [m.group(1) for m in re.finditer(r"^\s*(?:- )?run:\s*(.+?)\s*$", text, flags=re.MULTILINE)]


def test_jobs_in_order() -> None:
    assert list(_jobs()) == ["pruefen", "bauen", "veroeffentlichen"]


def test_triggers_are_version_tags_and_manual_start_only() -> None:
    head = _head()
    on = head.split("\non:\n", 1)[1].split("\npermissions:", 1)[0]
    assert re.findall(r"^  ([a-z_]+):", on, flags=re.MULTILINE) == ["push", "workflow_dispatch"]
    assert f'tags: ["{versioning.VERSION_TAG_GLOB}"]' in on
    for word in ("branches", "schedule", "pull_request"):
        assert word not in on, f"unerwarteter Auslöser {word}"
    assert re.search(r"tag:\n\s+description: .+\n\s+required: false", on), "Eingabe tag muss optional sein"


@pytest.mark.parametrize(("tag", "expected"), [
    ("v0.1.0", True), ("v10.20.30", True), ("v1.2", False), ("v1.2.3-rc1", False), ("test-tag", False),
    ("0.1.0", False),
])
def test_glob_and_pattern_agree(tag: str, expected: bool) -> None:
    # GitHub's filter: "+" means one or more of the preceding character class.
    glob_as_regex = "^" + re.escape(versioning.VERSION_TAG_GLOB).replace(r"\[0\-9\]\+", "[0-9]+") + "$"
    assert bool(re.match(glob_as_regex, tag)) is expected
    assert versioning.is_version_tag(tag) is expected


def test_write_permission_only_in_the_publish_job() -> None:
    assert "\npermissions:\n  contents: read\n" in _head()
    jobs = _jobs()
    assert "contents: write" in jobs["veroeffentlichen"]
    for name in ("pruefen", "bauen"):
        assert "contents: write" not in jobs[name]
    assert _text().count("contents: write") == 1


def test_no_secrets_and_only_actions_from_github() -> None:
    text = _text()
    assert "secrets." not in text
    assert "GH_TOKEN: ${{ github.token }}" in text
    for action in re.findall(r"uses:\s*(\S+)", text):
        assert action.startswith("actions/"), f"Action von Dritten: {action}"


def test_check_job_uses_the_commands_of_check_yml() -> None:
    # Only the Linux job; the Windows job gets its counterpart with Spec 040 T027.
    check = CHECK_WORKFLOW.read_text(encoding="utf-8").split("\n  check_windows:\n", 1)[0]
    job = _jobs()["pruefen"]
    for command in _run_commands(check):
        if not command.startswith("|"):
            assert command in _run_commands(job), f"{command!r} aus check.yml fehlt im Job pruefen"
    python = re.search(r'python-version: "([\d.]+)"', check)
    assert python and f'python-version: "{python.group(1)}"' in job
    assert "-c requirements-lock.txt" in job and "python -m tools.check" in _run_commands(job)
    assert 'python -m tools.release version_pruefen "$TAG"' in _run_commands(job)
    assert "if: env.TAG != ''" in job


def _matrix_entries() -> list[dict[str, str]]:
    include = _jobs()["bauen"].split("include:\n", 1)[1].split("    runs-on: ${{ matrix.runs-on }}", 1)[0]
    entries: list[dict[str, str]] = []
    for line in include.splitlines():
        match = re.match(r"^\s+(- )?([a-z-]+): (\S+)$", line)
        if match:
            if match.group(1):
                entries.append({})
            entries[-1][match.group(2)] = match.group(3)
    return entries


def test_build_job_is_a_matrix_with_two_linux_architectures() -> None:
    # Spec 039 FR-003: x86_64 on Ubuntu 22.04 (glibc 2.35), aarch64 on Ubuntu 24.04 arm64 (glibc 2.39).
    assert _matrix_entries() == [
        {"system": "linux", "arch": "x86_64", "runs-on": "ubuntu-22.04"},
        {"system": "linux", "arch": "aarch64", "runs-on": "ubuntu-24.04-arm"},
    ]
    from tools.release import notes
    assert [entry["arch"] for entry in _matrix_entries()] == [arch.machine for arch in notes.ARCHITECTURES]
    job = _jobs()["bauen"]
    assert "fail-fast: false" in job
    check = CHECK_WORKFLOW.read_text(encoding="utf-8")
    python = re.search(r'python-version: "([\d.]+)"', check)
    assert python and f'python-version: "{python.group(1)}"' in job


def test_build_job_builds_checks_and_starts_both_packages() -> None:
    job = _jobs()["bauen"]
    assert "python -m tools.release bauen --installieren\n" in job
    assert "python -m tools.release bauen --installieren --probe" in job
    # Spec 039 research R7: the inventory and the start test use the unpacked archive.
    assert 'tar -xzf dist/release/*.tar.gz -C "$RUNNER_TEMP/archive"' in job
    assert 'python -m tools.release bestand_pruefen "$ARCHIVE_FOLDER"' in _run_commands(job)
    assert job.count('CMD_PS_SELBSTTEST: "1"') == 2 and 'APPIMAGE_EXTRACT_AND_RUN: "1"' in job
    assert job.count("QT_QPA_PLATFORM: offscreen") == 2
    assert "timeout 60 dist/release/*.AppImage" in _run_commands(job)
    assert 'timeout 60 "$ARCHIVE_FOLDER/cmd-partitionscout"' in _run_commands(job)
    assert job.index("bestand_pruefen") < job.index("timeout 60")
    assert "name: release-${{ matrix.system }}-${{ matrix.arch }}" in job
    assert "pruefsummen" not in job and "SHA256SUMS" not in job
    assert "pip install" not in job, "die Bau-Umgebung richtet bauen --installieren ein"


def test_publish_job_skips_probe_builds_and_never_shows_half_a_release() -> None:
    job = _jobs()["veroeffentlichen"]
    assert "if: github.event_name == 'push' || inputs.tag != ''" in job
    assert "needs: bauen" in job
    create = [line for line in job.splitlines() if "gh release create" in line]
    assert len(create) == 1 and "--draft" in create[0] and "--verify-tag" in create[0]
    assert "gh release edit \"$TAG\" --draft=false" in job
    assert 'python3 -m tools.release notizen "${TAG#v}"' in job
    # Spec 039 research R6: one SHA256SUMS over all packages, written after merging the artifacts.
    assert "pattern: release-*" in job and "merge-multiple: true" in job
    assert job.index("download-artifact") < job.index("python3 -m tools.release pruefsummen dist/release") \
        < job.index("gh release create")
