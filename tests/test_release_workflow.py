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
    assert list(_jobs()) == ["pruefen", "pruefen_windows", "pruefen_macos", "bauen", "veroeffentlichen"]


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
    for name in ("pruefen", "pruefen_windows", "pruefen_macos", "bauen"):
        assert "contents: write" not in jobs[name]
    assert _text().count("contents: write") == 1


def test_no_secrets_and_only_actions_from_github() -> None:
    text = _text()
    assert "secrets." not in text
    assert "GH_TOKEN: ${{ github.token }}" in text
    for action in re.findall(r"uses:\s*(\S+)", text):
        assert action.startswith("actions/"), f"Action von Dritten: {action}"


def test_check_job_uses_the_commands_of_check_yml() -> None:
    # The Linux job; test_other_check_jobs_are_the_ones_of_check_yml has the others.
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


def _without_trailing_comments(job: str) -> str:
    """The job without the comment that belongs to the next one."""
    return re.sub(r"(\n+  #.*)+$", "", job.rstrip("\n"))


@pytest.mark.parametrize("system", ["windows", "macos"])
def test_other_check_jobs_are_the_ones_of_check_yml(system) -> None:
    """Spec 040 FR-010, Spec 042 FR-010: the same steps, only the checked out state differs."""
    text = CHECK_WORKFLOW.read_text(encoding="utf-8").split(f"\n  check_{system}:\n", 1)[1]
    check = _without_trailing_comments(re.split(r"^  [a-z_]+:\n", text, flags=re.MULTILINE)[0])
    job = _without_trailing_comments(_jobs()[f"pruefen_{system}"])
    ref = "        with:\n          ref: ${{ inputs.tag || github.ref }}\n"
    assert job.count(ref) == 1
    assert job.replace(ref, "") == check


def test_nothing_is_built_before_all_checks_passed() -> None:
    assert "    needs: [pruefen, pruefen_windows, pruefen_macos]\n" in _jobs()["bauen"]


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


def _steps() -> dict[str, str]:
    """The named steps of the build job."""
    parts = re.split(r"^      - ", _jobs()["bauen"], flags=re.MULTILINE)[1:]
    return {part.split("\n", 1)[0].removeprefix("name: "): part for part in parts if part.startswith("name: ")}


def test_build_job_is_a_matrix_of_all_targets() -> None:
    # Spec 039 FR-003: glibc 2.35 and 2.39; Spec 040 research R1: fixed Windows versions.
    assert _matrix_entries() == [
        {"system": "linux", "arch": "x86_64", "runs-on": "ubuntu-22.04", "python-arch": "x64"},
        {"system": "linux", "arch": "aarch64", "runs-on": "ubuntu-24.04-arm", "python-arch": "arm64"},
        {"system": "windows", "arch": "x64", "runs-on": "windows-2025", "python-arch": "x64"},
        {"system": "windows", "arch": "arm64", "runs-on": "windows-11-arm", "python-arch": "arm64"},
        {"system": "macos", "arch": "x64", "runs-on": "macos-15-intel", "python-arch": "x64"},
        {"system": "macos", "arch": "arm64", "runs-on": "macos-15", "python-arch": "arm64"},
    ]
    from tools.release import notes
    assert [(entry["system"], entry["arch"]) for entry in _matrix_entries()] == [
        (target.system, target.arch) for target in notes.TARGETS]
    job = _jobs()["bauen"]
    assert "fail-fast: false" in job and "architecture: ${{ matrix.python-arch }}" in job
    check = CHECK_WORKFLOW.read_text(encoding="utf-8")
    python = re.search(r'python-version: "([\d.]+)"', check)
    assert python and f'python-version: "{python.group(1)}"' in job


def test_build_step_for_every_system() -> None:
    job = _jobs()["bauen"]
    build = _steps()["Build the packages"]
    assert "python -m tools.release bauen --installieren\n" in build
    assert "python -m tools.release bauen --installieren --probe" in build
    # bash sets pipefail, so a failed build is not hidden by tee.
    assert "        shell: bash\n" in build and "| tee build.log" in build and "        if:" not in build
    assert "run: python -m tools.ci_annotation build.log" in job
    assert "name: release-${{ matrix.system }}-${{ matrix.arch }}" in job
    assert "pruefsummen" not in job and "SHA256SUMS" not in job
    assert "pip install" not in job, "die Bau-Umgebung richtet bauen --installieren ein"


def test_linux_packages_are_checked_and_started() -> None:
    job = _jobs()["bauen"]
    # Spec 039 research R7: the inventory and the start test use the unpacked archive.
    assert 'tar -xzf dist/release/*.tar.gz -C "$RUNNER_TEMP/archive"' in job
    assert 'python -m tools.release bestand_pruefen "$ARCHIVE_FOLDER"' in _run_commands(job)
    assert "timeout 60 dist/release/*.AppImage" in _run_commands(job)
    assert 'timeout 60 "$ARCHIVE_FOLDER/cmd-partitionscout"' in _run_commands(job)
    steps = _steps()
    for name in ("Start test of the AppImage", "Start test of the program from the tar.gz"):
        assert 'CMD_PS_SELBSTTEST: "1"' in steps[name] and "QT_QPA_PLATFORM: offscreen" in steps[name]
    assert 'APPIMAGE_EXTRACT_AND_RUN: "1"' in steps["Start test of the AppImage"]
    for name in ("Install system libraries for Qt", "Unpack the tar.gz", "Check the inventory of the tar.gz",
                 "Start test of the AppImage", "Start test of the program from the tar.gz"):
        assert "        if: matrix.system == 'linux'\n" in steps[name], name
    assert job.index("bestand_pruefen") < job.index("timeout 60")


def test_windows_package_is_checked_and_started() -> None:
    """Spec 040 FR-011, FR-012; contracts/release-workflow.md."""
    steps = _steps()
    names = ["Unpack the ZIP", "Check the inventory of the ZIP", "Start test of the program from the ZIP"]
    order = list(steps)
    assert [name for name in order if name in names] == names
    for name in names:
        assert "        if: matrix.system == 'windows'\n        shell: bash\n" in steps[name], name
    # The ZIP is expected under the name of its architecture, in a folder with a space and an umlaut.
    assert "dist/release/*-windows-${{ matrix.arch }}.zip" in steps[names[0]]
    folder = re.search(r"WINDOWS_FOLDER: (.+)", _jobs()["bauen"])
    assert folder and " " in folder.group(1).rsplit("/", 1)[1] and "ü" in folder.group(1)
    assert 'bestand_pruefen "$WINDOWS_FOLDER"/*/' in steps[names[1]]
    start = steps[names[2]]
    assert 'timeout 60 "$WINDOWS_FOLDER"/*/cmd-partitionscout.exe' in start
    assert 'CMD_PS_SELBSTTEST: "1"' in start and "CMD_PS_SELBSTTEST_BERICHT:" in start
    assert "QT_QPA_PLATFORM:" not in start, "der Starttest soll die echte Windows-Anbindung laden"
    assert "QT_QPA_PLATFORM" not in _jobs()["bauen"].split("    steps:\n", 1)[0]
    report = steps["Show the report of the start test"]
    assert "if: always() && matrix.system == 'windows'" in report and 'cat "$WINDOWS_REPORT"' in report


def test_macos_package_is_checked_and_started() -> None:
    """Spec 042 FR-006, FR-012; contracts/release-workflow.md."""
    steps = _steps()
    names = ["Copy the app from the DMG", "Check the signature of the app", "Check the inventory of the app",
             "Start test of the app", "Take pictures of the application", "Take a picture of the screen"]
    assert [name for name in steps if name in names] == names
    for name in names:
        assert "        if: matrix.system == 'macos'\n" in steps[name], name
    assert "dist/release/*-macos-${{ matrix.arch }}.dmg" in steps[names[0]]
    folder = re.search(r"MACOS_FOLDER: (.+)", _jobs()["bauen"])
    assert folder and " " in folder.group(1) and "ü" in folder.group(1)
    assert "codesign --verify --deep --strict" in steps[names[1]]
    assert 'bestand_pruefen "$MACOS_FOLDER/CMD PartitionScout.app"' in steps[names[2]]
    start = steps[names[3]]
    assert 'CMD_PS_SELBSTTEST: "1"' in start and "timeout-minutes: 3" in start and "QT_QPA_PLATFORM:" not in start
    assert "shell: bash" in start, "sonst verdeckt tee einen Fehler"
    for name in names:      # only the picture of the screen may fail
        assert ("continue-on-error: true" in steps[name]) is (name == names[-1]), name


def test_pictures_are_kept_but_never_published() -> None:
    """Spec 042 FR-013: the publish job only downloads the artifacts release-*."""
    job = _jobs()["bauen"]
    assert "name: screenshots-${{ matrix.system }}-${{ matrix.arch }}" in job
    assert "if: always() && matrix.system == 'macos'" in job
    assert 'bildschirmfotos "$SCREENSHOTS"' in job
    assert re.findall(r"pattern: (\S+)", _jobs()["veroeffentlichen"]) == ["release-*"]
    assert "SCREENSHOTS: build/" in job, "nicht unter dist/release/"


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
