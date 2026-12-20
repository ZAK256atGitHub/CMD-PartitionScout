"""Snapshots of a generator run without VICE for every scenario (Spec 031 FR-006, research R5).

Before ``build_scenario`` is split up, these snapshots pin what a run does
with the stand-ins of ``test_vice_testdata_build.Pipeline``: the calls to
HD-Tools in order, the drives added and removed, every VICE session with its
image and whether it was ended, all output lines (durations as ``<t>``) and
the result. The checked-in files are copied first, so every run ends with
UNVERÄNDERT if image and expected values come out the same.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

from snapshots import assert_matches_snapshot
from test_vice_testdata_build import Pipeline, _copy_checked_in

pytestmark = pytest.mark.skipif(sys.version_info < (3, 11), reason="Werkzeug benötigt Python ≥ 3.11")

SCENARIO_DIR = Path(__file__).resolve().parent.parent / "tools" / "vice_testdata" / "scenarios"
SCENARIOS = sorted(path.stem for path in SCENARIO_DIR.glob("*.toml"))


def test_every_scenario_file_has_a_snapshot_run() -> None:
    assert len(SCENARIOS) == 18


@pytest.mark.parametrize("name", SCENARIOS)
def test_generator_run_is_unchanged(tmp_path: Path, monkeypatch, real_image, name: str) -> None:
    pipeline = Pipeline(tmp_path, monkeypatch, real_image, name)
    _copy_checked_in(pipeline.settings, (name,))
    result = pipeline.run()
    assert_matches_snapshot(f"build-{name}", pipeline.record(result))
