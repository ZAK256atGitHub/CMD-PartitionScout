"""Direct tests of the lock backends in ``file_lock.py``.

The Linux backend works on real files. The Windows backend is checked with a
stand-in for ``msvcrt``, so its decisions also run on Linux; whether
``msvcrt.locking`` behaves as assumed can only be shown on Windows.
"""

import errno
import fcntl
import os
import sys
import types
from pathlib import Path

import pytest

from cmd_partitionscout import file_lock
from cmd_partitionscout.file_lock import (
    LinuxFileLockBackend,
    LockResult,
    WindowsFileLockBackend,
)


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


# --- Linux -------------------------------------------------------------------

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


@pytest.mark.skipif(os.geteuid() == 0, reason="root may read any file")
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


# --- Windows (with a stand-in for msvcrt) ------------------------------------

class _FakeMsvcrt(types.ModuleType):
    LK_UNLCK = 0
    LK_NBLCK = 2

    def __init__(self, held: bool = False) -> None:
        super().__init__("msvcrt")
        self.held = held
        self.calls: list[tuple[int, int, int]] = []

    def locking(self, fd: int, mode: int, nbytes: int) -> None:
        self.calls.append((fd, mode, nbytes))
        if mode == self.LK_NBLCK:
            if self.held:
                raise OSError(errno.EACCES, "locked")
            self.held = True
        elif mode == self.LK_UNLCK:
            self.held = False


@pytest.fixture
def fake_msvcrt(monkeypatch):
    module = _FakeMsvcrt()
    monkeypatch.setitem(sys.modules, "msvcrt", module)
    return module


def test_windows_locks_the_first_byte_and_unlocks_it(tmp_path: Path, fake_msvcrt) -> None:
    path = _dhd(tmp_path)

    result, lock = WindowsFileLockBackend().acquire(path)

    assert result == LockResult.SUCCESS
    assert fake_msvcrt.held
    assert [call[1:] for call in fake_msvcrt.calls] == [(_FakeMsvcrt.LK_NBLCK, 1)]
    lock.release()
    lock.release()
    assert not fake_msvcrt.held
    assert [call[1:] for call in fake_msvcrt.calls] == [
        (_FakeMsvcrt.LK_NBLCK, 1),
        (_FakeMsvcrt.LK_UNLCK, 1),
    ]


def test_windows_held_lock_is_already_locked(tmp_path: Path, fake_msvcrt) -> None:
    path = _dhd(tmp_path)
    fake_msvcrt.held = True

    assert WindowsFileLockBackend().acquire(path) == (LockResult.ALREADY_LOCKED, None)


def test_windows_missing_file_and_directory(tmp_path: Path, fake_msvcrt) -> None:
    directory = tmp_path / "folder.dhd"
    directory.mkdir()
    backend = WindowsFileLockBackend()

    assert backend.acquire(tmp_path / "missing.dhd") == (LockResult.NOT_FOUND, None)
    assert backend.acquire(directory) == (LockResult.ACCESS_DENIED, None)
    assert fake_msvcrt.calls == []


@pytest.mark.parametrize(
    ("exc", "expected"),
    [
        (FileNotFoundError(errno.ENOENT, "gone"), LockResult.NOT_FOUND),
        (PermissionError(errno.EACCES, "denied"), LockResult.ACCESS_DENIED),
        (OSError(errno.EIO, "i/o error"), LockResult.ACCESS_DENIED),
    ],
)
def test_windows_open_errors(tmp_path: Path, monkeypatch, fake_msvcrt, exc, expected) -> None:
    path = _dhd(tmp_path)

    def failing_open(self, *args, **kwargs):
        raise exc

    monkeypatch.setattr(Path, "open", failing_open)

    assert WindowsFileLockBackend().acquire(path) == (expected, None)


def test_default_backend_matches_the_platform() -> None:
    expected = WindowsFileLockBackend if sys.platform == "win32" else LinuxFileLockBackend
    assert isinstance(file_lock.default_file_lock_backend, expected)
