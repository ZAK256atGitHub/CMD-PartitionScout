from __future__ import annotations

from enum import Enum
from pathlib import Path
from typing import BinaryIO, Protocol
import errno
import sys


class LockResult(Enum):
    SUCCESS = "success"
    ALREADY_LOCKED = "already_locked"
    NOT_FOUND = "not_found"
    ACCESS_DENIED = "access_denied_or_unopenable"
    INVALID_EXTENSION = "invalid_extension"


class AcquiredLock(Protocol):
    def release(self) -> None:
        ...


class LinuxFileLock:
    def __init__(self, file: BinaryIO) -> None:
        self._file = file
        self._released = False

    def release(self) -> None:
        if self._released:
            return
        self._released = True
        try:
            import fcntl

            fcntl.flock(self._file.fileno(), fcntl.LOCK_UN)
        finally:
            self._file.close()


class LinuxFileLockBackend:
    def acquire(self, path: Path) -> tuple[LockResult, AcquiredLock | None]:
        if not path.exists():
            return LockResult.NOT_FOUND, None
        if not path.is_file():
            return LockResult.ACCESS_DENIED, None

        try:
            import fcntl

            file = path.open("rb")
            try:
                fcntl.flock(file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            except (BlockingIOError, PermissionError) as exc:
                file.close()
                if isinstance(exc, BlockingIOError) or getattr(exc, "errno", None) in (
                    errno.EACCES,
                    errno.EAGAIN,
                ):
                    return LockResult.ALREADY_LOCKED, None
                return LockResult.ACCESS_DENIED, None
            except OSError:
                file.close()
                return LockResult.ACCESS_DENIED, None
            return LockResult.SUCCESS, LinuxFileLock(file)
        except FileNotFoundError:
            return LockResult.NOT_FOUND, None
        except (PermissionError, IsADirectoryError):
            return LockResult.ACCESS_DENIED, None
        except OSError:
            return LockResult.ACCESS_DENIED, None


class WindowsFileLock:
    def __init__(self, file: BinaryIO) -> None:
        self._file = file
        self._released = False

    def release(self) -> None:
        if self._released:
            return
        self._released = True
        try:
            import msvcrt

            self._file.seek(0)
            # msvcrt only exists on Windows; the tests use a stand-in on Linux.
            msvcrt.locking(self._file.fileno(), msvcrt.LK_UNLCK, 1)  # type: ignore[attr-defined]
        finally:
            self._file.close()


class WindowsFileLockBackend:
    def acquire(self, path: Path) -> tuple[LockResult, AcquiredLock | None]:
        if not path.exists():
            return LockResult.NOT_FOUND, None
        if not path.is_file():
            return LockResult.ACCESS_DENIED, None

        try:
            import msvcrt

            file = path.open("rb")
            file.seek(0)
            try:
                msvcrt.locking(file.fileno(), msvcrt.LK_NBLCK, 1)  # type: ignore[attr-defined]
            except OSError:
                file.close()
                return LockResult.ALREADY_LOCKED, None
            return LockResult.SUCCESS, WindowsFileLock(file)
        except FileNotFoundError:
            return LockResult.NOT_FOUND, None
        except (PermissionError, IsADirectoryError):
            return LockResult.ACCESS_DENIED, None
        except OSError:
            return LockResult.ACCESS_DENIED, None


if sys.platform == "win32":
    default_file_lock_backend = WindowsFileLockBackend()
else:
    default_file_lock_backend = LinuxFileLockBackend()
