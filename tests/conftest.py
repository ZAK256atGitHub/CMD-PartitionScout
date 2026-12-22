"""Shared fixtures of the test suite."""

from __future__ import annotations

import os
import shutil
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

import pytest

import real_images
from publish_helpers import answer, git_env, publish_settings, send_clone  # noqa: F401  (fixtures of Spec 033, 034)


@dataclass(frozen=True)
class RealImage:
    """An unpacked real image with expected values and manifest entry (Spec 021)."""

    name: str
    path: Path
    expected: dict
    manifest: dict


# From this size on, or with LUN files, a set is unpacked only once per test run
# (Spec 024, research R6): viele_luns has about 1.6 GB, gross 256 MiB.
SHARED_FROM_BYTES = 256 * 1024 * 1024


def is_shared(name: str) -> bool:
    entry = real_images.manifest_entry(name)
    return bool(entry.get("lun_files")) or entry["size_bytes"] >= SHARED_FROM_BYTES


@pytest.fixture(scope="session")
def _shared_real_images(tmp_path_factory) -> dict[str, Path]:
    """Session-wide store of the large sets that are unpacked only once."""
    return {"_base": tmp_path_factory.mktemp("real_shared")}


@pytest.fixture
def real_image(tmp_path: Path, _shared_real_images: dict[str, Path]):
    """Factory: ``real_image("leer")`` unpacks the scenario into ``tmp_path``.

    Large sets (``is_shared``) are unpacked only once per test run into a
    session-wide folder; tests may only read them. A test that wants to change
    a set (e.g. leave out a LUN file) copies it into ``tmp_path``.
    The application locks the DHD file and all LUN files when opening; tests
    that open a session-wide set must close it again.
    """

    def factory(name: str) -> RealImage:
        if name not in real_images.scenario_names():
            pytest.fail(f"Echtes Abbild {name!r} ist nicht eingecheckt (test_data/real/manifest.json)")
        if is_shared(name):
            path = _shared_real_images.get(name)
            if path is None:
                target = _shared_real_images["_base"] / name
                target.mkdir()
                path = _shared_real_images[name] = real_images.unpack(name, target)
        else:
            target = tmp_path / "real" / name
            target.mkdir(parents=True, exist_ok=True)
            path = real_images.unpack(name, target)
        return RealImage(name, path, real_images.expected(name), real_images.manifest_entry(name))

    return factory


@pytest.fixture
def real_dhd_alone(tmp_path: Path, real_image):
    """Factory: ``real_dhd_alone("viele_luns")`` copies only the DHD file of a set into ``tmp_path``.

    This checks how the application handles a DHD file without its LUN files
    without changing the session-wide set.
    """

    def factory(name: str) -> Path:
        source = real_image(name).path
        target = tmp_path / "alone" / name
        target.mkdir(parents=True, exist_ok=True)
        return real_images.copy_sparse(source, target / source.name)

    return factory


@pytest.fixture
def real_set_copy(tmp_path: Path, real_image):
    """Factory: ``real_set_copy("luns_grenze")`` copies a whole set (DHD and LUN files) into ``tmp_path``.

    For tests that might write into the folder of the source.
    """

    def factory(name: str) -> Path:
        source = real_image(name).path
        target = tmp_path / "set" / name
        target.mkdir(parents=True, exist_ok=True)
        for path in source.parent.iterdir():
            if path.name.startswith(source.stem + "."):
                real_images.copy_sparse(path, target / path.name)
        return target / source.name

    return factory


@pytest.fixture(scope="session")
def pristine_image(_shared_real_images: dict[str, Path]):
    """Factory: ``pristine_image("klein")`` gives the DHD file of a set unpacked once per test run.

    For the mutation tests (Spec 025, research R5): the sets are only read;
    every damage first copies them into its own folder with ``mutations.prepare``.
    Uses the same session-wide store as ``real_image``, so that large sets such
    as ``viele_luns`` are unpacked only once.
    """

    def factory(name: str) -> Path:
        if name not in real_images.scenario_names():
            pytest.fail(f"Echtes Abbild {name!r} ist nicht eingecheckt (test_data/real/manifest.json)")
        path = _shared_real_images.get(name)
        if path is None:
            target = _shared_real_images["_base"] / name
            target.mkdir()
            path = _shared_real_images[name] = real_images.unpack(name, target)
        return path

    return factory


# --- Spec 040: no test waits for a dialog that nobody closes ----------------

_BLOCKING_DIALOGS = {
    "QMessageBox": ("about", "aboutQt", "critical", "information", "question", "warning"),
    "QFileDialog": ("getOpenFileName", "getOpenFileNames", "getSaveFileName", "getExistingDirectory"),
}


@pytest.fixture(autouse=True)
def _no_unexpected_dialogs(monkeypatch: pytest.MonkeyPatch) -> None:
    """A dialog the test did not replace fails at once instead of blocking the run."""
    widgets = sys.modules.get("PySide6.QtWidgets")
    if widgets is None:
        return

    def refuse(name: str):
        def dialog(*args: object, **kwargs: object) -> None:
            texts = [arg for arg in args if isinstance(arg, str)]
            raise AssertionError(f"unerwarteter Dialog {name}: {texts}")
        return dialog

    for class_name, methods in _BLOCKING_DIALOGS.items():
        for method in methods:
            monkeypatch.setattr(getattr(widgets, class_name), method, refuse(f"{class_name}.{method}"))


# --- Spec 030: separate temp folders under mutmut (research R3) -------------
#
# mutmut runs one pytest session per mutant, several of them in parallel, and
# sets MUTANT_UNDER_TEST in each. Sessions sharing pytest's temp root remove
# each other's folders; tests then fail and the mutant counts as killed
# although no test noticed it. Each session therefore gets its own basetemp,
# and every test's tmp_path is removed right after the test to keep the space
# small. Without MUTANT_UNDER_TEST nothing changes.

_MUTANT_BASETEMP_PREFIX = "mutant-"


def _under_mutmut() -> bool:
    return bool(os.environ.get("MUTANT_UNDER_TEST"))


def pytest_configure(config: pytest.Config) -> None:
    if _under_mutmut() and config.option.basetemp is None:
        config.option.basetemp = tempfile.mkdtemp(prefix=_MUTANT_BASETEMP_PREFIX)


def pytest_unconfigure(config: pytest.Config) -> None:
    basetemp = config.option.basetemp
    if _under_mutmut() and basetemp and Path(basetemp).name.startswith(_MUTANT_BASETEMP_PREFIX):
        shutil.rmtree(basetemp, ignore_errors=True)


@pytest.fixture(autouse=True)
def _remove_tmp_path_under_mutmut(request: pytest.FixtureRequest):
    """Under mutmut remove the test's tmp_path right after the test."""
    path = None
    if _under_mutmut() and "tmp_path" in request.fixturenames:
        # Ask for it before the test: once tmp_path is torn down it is gone.
        path = request.getfixturevalue("tmp_path")
    yield
    if path is not None:
        shutil.rmtree(path, ignore_errors=True)
