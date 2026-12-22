"""The lock backends of ``file_lock.py``: decisions of the Windows backend.

The Windows calls are replaced by a stand-in here, so the decisions run on every
system. The real calls are tested in ``test_file_lock_windows.py``, the Linux
backend in ``test_file_lock_linux.py``.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

from cmd_partitionscout import file_lock
from cmd_partitionscout.file_lock import (
    LOCK_OFFSET,
    LinuxFileLockBackend,
    LockResult,
    WindowsApiError,
    WindowsFileLockBackend,
)

HANDLE = 77


class _FakeApi:
    """Records the calls; ``errors`` gives the error code per call name."""

    def __init__(self, **errors: int) -> None:
        self.errors = errors
        self.calls: list[tuple[object, ...]] = []

    def _call(self, name: str, *args: object) -> None:
        self.calls.append((name, *args))
        if name in self.errors:
            raise WindowsApiError(self.errors[name])

    def open_read_shared(self, path: str) -> int:
        self._call("open", path)
        return HANDLE

    def lock_byte(self, handle: int, offset: int) -> None:
        self._call("lock", handle, offset)

    def unlock_byte(self, handle: int, offset: int) -> None:
        self._call("unlock", handle, offset)

    def close(self, handle: int) -> None:
        self._call("close", handle)


@pytest.fixture
def dhd(tmp_path: Path) -> Path:
    path = tmp_path / "image.dhd"
    path.write_bytes(b"\x00" * 16)
    return path


def test_windows_locks_far_behind_the_file_and_releases_once(dhd: Path) -> None:
    api = _FakeApi()

    result, lock = WindowsFileLockBackend(api).acquire(dhd)

    assert result == LockResult.SUCCESS and lock is not None
    assert api.calls == [("open", str(dhd)), ("lock", HANDLE, LOCK_OFFSET)]
    # Never inside an image: a locked range could not be read by the evaluation.
    assert LOCK_OFFSET == 2 ** 62
    lock.release()
    lock.release()
    assert api.calls[2:] == [("unlock", HANDLE, LOCK_OFFSET), ("close", HANDLE)]


ERROR_RESULTS = [
    (2, LockResult.NOT_FOUND),          # file vanished after the check
    (3, LockResult.NOT_FOUND),          # folder vanished
    (32, LockResult.ALREADY_LOCKED),    # open for writing elsewhere
    (33, LockResult.ALREADY_LOCKED),    # second instance
    (997, LockResult.ALREADY_LOCKED),
    (5, LockResult.ACCESS_DENIED),
    (1, LockResult.ACCESS_DENIED),      # e.g. a file system without locks
]


@pytest.mark.parametrize(("code", "expected"), ERROR_RESULTS)
def test_windows_open_errors(dhd: Path, code: int, expected: LockResult) -> None:
    api = _FakeApi(open=code)
    assert WindowsFileLockBackend(api).acquire(dhd) == (expected, None)
    assert api.calls == [("open", str(dhd))]


@pytest.mark.parametrize(("code", "expected"), ERROR_RESULTS)
def test_windows_failed_lock_closes_the_handle(dhd: Path, code: int, expected: LockResult) -> None:
    api = _FakeApi(lock=code)
    assert WindowsFileLockBackend(api).acquire(dhd) == (expected, None)
    assert api.calls[-1] == ("close", HANDLE)


def test_windows_failed_unlock_still_closes_the_handle(dhd: Path) -> None:
    api = _FakeApi(unlock=158)
    _, lock = WindowsFileLockBackend(api).acquire(dhd)
    assert lock is not None
    lock.release()
    assert api.calls[-1] == ("close", HANDLE)


def test_windows_missing_file_and_directory(tmp_path: Path) -> None:
    api = _FakeApi()
    directory = tmp_path / "folder.dhd"
    directory.mkdir()
    backend = WindowsFileLockBackend(api)

    assert backend.acquire(tmp_path / "missing.dhd") == (LockResult.NOT_FOUND, None)
    assert backend.acquire(directory) == (LockResult.ACCESS_DENIED, None)
    assert api.calls == []


def test_windows_unreachable_path_is_access_denied(dhd: Path, monkeypatch) -> None:
    def failing(self, *args, **kwargs):
        raise PermissionError("denied")

    monkeypatch.setattr(Path, "exists", failing)
    assert WindowsFileLockBackend(_FakeApi()).acquire(dhd) == (LockResult.ACCESS_DENIED, None)


def test_default_backend_matches_the_platform() -> None:
    expected = WindowsFileLockBackend if sys.platform == "win32" else LinuxFileLockBackend
    assert isinstance(file_lock.default_file_lock_backend, expected)
