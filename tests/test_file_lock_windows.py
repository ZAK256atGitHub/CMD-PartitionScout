"""The Windows lock on real files and with real second processes (Spec 040 FR-009).

Every row of the table in specs/040-release-windows/contracts/windows-package.md.
"""

from __future__ import annotations

import mmap
import subprocess
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import pytest

from cmd_partitionscout.file_lock import LockResult, default_file_lock_backend

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Dateisperre von Windows")

SIZE = 300_000
CONTENT = bytes(range(256)) * (SIZE // 256 + 1)
SRC = Path(__file__).resolve().parent.parent / "src"


@pytest.fixture
def dhd(tmp_path: Path) -> Path:
    path = tmp_path / "Abbild mit Ümlaut.dhd"
    path.write_bytes(CONTENT)
    return path


@contextmanager
def _locked(path: Path) -> Iterator[None]:
    result, lock = default_file_lock_backend.acquire(path)
    assert result == LockResult.SUCCESS and lock is not None
    try:
        yield
    finally:
        lock.release()


def _other_process(code: str, path: Path) -> str:
    """Run ``code`` with ``path`` in its own process; return its output or the name of the exception."""
    script = ("import sys\nfrom pathlib import Path\npath = Path(sys.argv[1])\n"
              f"try:\n    {code}\nexcept OSError as exc:\n    print(type(exc).__name__)\n")
    result = subprocess.run([sys.executable, "-c", script, str(path)], capture_output=True, encoding="utf-8",
                            errors="replace", timeout=60, check=False)
    assert result.returncode == 0, result.stderr
    return result.stdout.strip()


@contextmanager
def _held_by_other_process(code: str, path: Path) -> Iterator[None]:
    """Keep ``code`` (it defines ``held``) alive in another process."""
    script = (f"import sys\nsys.path.insert(0, {str(SRC)!r})\nfrom pathlib import Path\npath = Path(sys.argv[1])\n"
              f"{code}\nprint('ready', flush=True)\nsys.stdin.readline()\n")
    with subprocess.Popen([sys.executable, "-c", script, str(path)], stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, encoding="utf-8") as process:
        assert process.stdin is not None and process.stdout is not None
        try:
            assert process.stdout.readline().strip() == "ready"
            yield
        finally:
            process.stdin.write("\n")
            process.stdin.flush()
            process.wait(timeout=60)


WRITE = "path.open('r+b').close(); print('ok')"
DELETE = "path.unlink(); print('ok')"
READ = "print(len(path.read_bytes()))"


@pytest.mark.parametrize("kind", ["normal", "empty", "read-only"])
def test_free_file_is_locked(dhd: Path, kind: str) -> None:
    if kind == "empty":
        dhd.write_bytes(b"")
    if kind == "read-only":
        dhd.chmod(0o444)
    try:
        with _locked(dhd):
            pass
    finally:
        dhd.chmod(0o644)


def test_locked_file_is_read_completely_in_the_same_process(dhd: Path) -> None:
    with _locked(dhd):
        assert dhd.read_bytes() == CONTENT
        with dhd.open("rb") as handle, mmap.mmap(handle.fileno(), 0, access=mmap.ACCESS_READ) as view:
            assert view[:] == CONTENT


def test_other_process_may_read_but_not_write_or_delete(dhd: Path) -> None:
    with _locked(dhd):
        assert _other_process(READ, dhd) == str(len(CONTENT))
        assert _other_process(WRITE, dhd) == "PermissionError"
        assert _other_process(DELETE, dhd) == "PermissionError"
        assert dhd.read_bytes() == CONTENT
    assert _other_process(WRITE, dhd) == "ok"
    assert _other_process(DELETE, dhd) == "ok"
    assert not dhd.exists()


def test_second_lock_in_the_same_process_is_already_locked(dhd: Path) -> None:
    with _locked(dhd):
        assert default_file_lock_backend.acquire(dhd) == (LockResult.ALREADY_LOCKED, None)
    with _locked(dhd):
        pass


def test_lock_of_a_second_instance_is_already_locked(dhd: Path) -> None:
    code = ("from cmd_partitionscout.file_lock import default_file_lock_backend\n"
            "result, held = default_file_lock_backend.acquire(path)\nassert held is not None, result")
    with _held_by_other_process(code, dhd):
        assert default_file_lock_backend.acquire(dhd) == (LockResult.ALREADY_LOCKED, None)
    with _locked(dhd):
        pass


def test_file_open_for_writing_elsewhere_is_already_locked(dhd: Path) -> None:
    with _held_by_other_process("held = path.open('r+b')", dhd):
        assert default_file_lock_backend.acquire(dhd) == (LockResult.ALREADY_LOCKED, None)
    with _locked(dhd):
        pass


def test_missing_file_and_directory(tmp_path: Path) -> None:
    directory = tmp_path / "folder.dhd"
    directory.mkdir()
    assert default_file_lock_backend.acquire(tmp_path / "missing.dhd") == (LockResult.NOT_FOUND, None)
    assert default_file_lock_backend.acquire(directory) == (LockResult.ACCESS_DENIED, None)


def test_file_without_read_permission_is_access_denied(dhd: Path) -> None:
    everyone = "*S-1-1-0"
    subprocess.run(["icacls", str(dhd), "/deny", f"{everyone}:(RD)"], check=True, capture_output=True)
    try:
        assert default_file_lock_backend.acquire(dhd) == (LockResult.ACCESS_DENIED, None)
    finally:
        subprocess.run(["icacls", str(dhd), "/remove:d", everyone], check=True, capture_output=True)
