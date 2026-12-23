"""The Linux lock backend of ``file_lock.py`` on real files with ``flock``.

macOS uses the same backend, so these tests run there too (Spec 042 FR-011).
"""

from __future__ import annotations

import errno
from pathlib import Path

import pytest

from cmd_partitionscout.file_lock import LinuxFileLockBackend, LockResult
from lock_helpers import needs_unreadable_files

fcntl = pytest.importorskip("fcntl", reason="flock gibt es nur unter Linux und Unix")


def _dhd(tmp_path: Path, name: str = "image.dhd") -> Path:
    path = tmp_path / name
    path.write_bytes(b"\x00" * 16)
    return path


def _is_free(path: Path) -> bool:
    with path.open("rb") as check:
        try:
            fcntl.flock(check.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return False
        fcntl.flock(check.fileno(), fcntl.LOCK_UN)
        return True

def test_linux_lock_is_held_until_release(tmp_path: Path) -> None:
    path = _dhd(tmp_path)

    result, lock = LinuxFileLockBackend().acquire(path)

    assert result == LockResult.SUCCESS
    assert not _is_free(path)
    lock.release()
    assert _is_free(path)


def test_linux_release_twice_is_harmless(tmp_path: Path) -> None:
    path = _dhd(tmp_path)
    _, lock = LinuxFileLockBackend().acquire(path)

    lock.release()
    lock.release()

    assert _is_free(path)


def test_linux_missing_file(tmp_path: Path) -> None:
    assert LinuxFileLockBackend().acquire(tmp_path / "missing.dhd") == (LockResult.NOT_FOUND, None)


def test_linux_directory_is_access_denied(tmp_path: Path) -> None:
    directory = tmp_path / "folder.dhd"
    directory.mkdir()

    assert LinuxFileLockBackend().acquire(directory) == (LockResult.ACCESS_DENIED, None)


def test_linux_second_lock_on_the_same_file_is_already_locked(tmp_path: Path) -> None:
    path = _dhd(tmp_path)
    backend = LinuxFileLockBackend()
    _, first = backend.acquire(path)
    try:
        assert backend.acquire(path) == (LockResult.ALREADY_LOCKED, None)
    finally:
        first.release()


@needs_unreadable_files
def test_linux_unreadable_file_is_access_denied(tmp_path: Path) -> None:
    path = _dhd(tmp_path)
    path.chmod(0o000)
    try:
        assert LinuxFileLockBackend().acquire(path) == (LockResult.ACCESS_DENIED, None)
    finally:
        path.chmod(0o644)


def _flock_raising(exc: BaseException):
    def flock(fd, operation):
        if operation & fcntl.LOCK_EX:
            raise exc
    return flock


@pytest.mark.parametrize(
    ("exc", "expected"),
    [
        # Some file systems report a held lock as EACCES/EAGAIN instead of
        # BlockingIOError.
        (PermissionError(errno.EACCES, "locked"), LockResult.ALREADY_LOCKED),
        (PermissionError(errno.EPERM, "not permitted"), LockResult.ACCESS_DENIED),
        # e.g. a file system without flock support
        (OSError(errno.ENOLCK, "no locks"), LockResult.ACCESS_DENIED),
    ],
)
def test_linux_flock_errors(tmp_path: Path, monkeypatch, exc, expected) -> None:
    path = _dhd(tmp_path)
    monkeypatch.setattr(fcntl, "flock", _flock_raising(exc))

    assert LinuxFileLockBackend().acquire(path) == (expected, None)


@pytest.mark.parametrize(
    ("exc", "expected"),
    [
        # The file vanishes between the existence check and opening it.
        (FileNotFoundError(errno.ENOENT, "gone"), LockResult.NOT_FOUND),
        (PermissionError(errno.EACCES, "denied"), LockResult.ACCESS_DENIED),
        (OSError(errno.EIO, "i/o error"), LockResult.ACCESS_DENIED),
    ],
)
def test_linux_open_errors(tmp_path: Path, monkeypatch, exc, expected) -> None:
    path = _dhd(tmp_path)

    def failing_open(self, *args, **kwargs):
        raise exc

    monkeypatch.setattr(Path, "open", failing_open)

    assert LinuxFileLockBackend().acquire(path) == (expected, None)
