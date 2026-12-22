"""Spec 030 research R3: under mutmut every test session gets its own temp folder.

mutmut runs one pytest session per mutant, several in parallel. The hooks in
``conftest.py`` give each session its own ``basetemp``, remove it at the end and
remove the ``tmp_path`` of every test right after the test. Without
``MUTANT_UNDER_TEST`` nothing changes. These tests run the real ``conftest.py``
in a pytest subprocess on the probe test below.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

PROJECT_DIR = Path(__file__).resolve().parent.parent
PROBE = "tests/test_mutmut_isolation.py::test_probe_records_its_temp_folders"


def test_probe_records_its_temp_folders(tmp_path: Path, request) -> None:
    """Probe for the subprocess: writes its folders to ``MUTMUT_PROBE_OUT``."""
    out = os.environ.get("MUTMUT_PROBE_OUT")
    if not out:
        pytest.skip("only runs as probe in a subprocess")
    (tmp_path / "file.bin").write_bytes(b"x")
    Path(out).write_text(json.dumps({
        "tmp_path": str(tmp_path),
        "basetemp": str(request.config._tmp_path_factory.getbasetemp()),
    }), encoding="utf-8")


def _run_probe(tmp_path: Path, *, mutant: str | None, extra: list[str] = ()) -> dict:
    out = tmp_path / "probe.json"
    temp_root = tmp_path / "tmp"
    temp_root.mkdir()
    env = dict(os.environ, MUTMUT_PROBE_OUT=str(out), TMPDIR=str(temp_root), TEMP=str(temp_root), TMP=str(temp_root))
    env.pop("MUTANT_UNDER_TEST", None)
    if mutant is not None:
        env["MUTANT_UNDER_TEST"] = mutant
    done = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", *extra, PROBE],
        cwd=PROJECT_DIR, env=env, capture_output=True, encoding="utf-8", errors="replace", timeout=120,
    )
    assert done.returncode == 0, done.stdout + done.stderr
    result = json.loads(out.read_text(encoding="utf-8"))
    result["temp_root"] = temp_root
    return result


def test_without_mutmut_temp_folders_stay(tmp_path: Path) -> None:
    result = _run_probe(tmp_path, mutant=None)
    assert Path(result["tmp_path"]).is_dir()
    assert not Path(result["basetemp"]).name.startswith("mutant-")


def test_under_mutmut_each_session_has_its_own_basetemp_that_is_removed(tmp_path: Path) -> None:
    result = _run_probe(tmp_path, mutant="cmd_partitionscout.x__mutmut_1")
    basetemp = Path(result["basetemp"])
    assert basetemp.name.startswith("mutant-")
    assert basetemp.parent.resolve() == result["temp_root"].resolve()
    assert not Path(result["tmp_path"]).exists()
    assert not basetemp.exists()


def test_under_mutmut_an_explicit_basetemp_is_kept(tmp_path: Path) -> None:
    explicit = tmp_path / "explicit"
    result = _run_probe(tmp_path, mutant="cmd_partitionscout.x__mutmut_1", extra=["--basetemp", str(explicit)])
    assert Path(result["basetemp"]).resolve() == explicit.resolve()
    assert explicit.is_dir()
