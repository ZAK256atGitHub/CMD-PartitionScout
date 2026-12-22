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


# --- Windows -------------------------------------------------------------------
#
# Two means work together (Spec 040 research R3): the file is opened with read
# sharing only, so no other program can open it for writing or delete it, and one
# byte far behind the end of the file is locked, which a second instance of the
# application notices. A lock on the content itself would also block the reads of
# this application, because the evaluation opens the files again.

ERROR_FILE_NOT_FOUND = 2
ERROR_PATH_NOT_FOUND = 3
ERROR_SHARING_VIOLATION = 32
ERROR_LOCK_VIOLATION = 33
ERROR_IO_PENDING = 997

LOCK_OFFSET = 1 << 62

_WINDOWS_RESULTS = {
    ERROR_FILE_NOT_FOUND: LockResult.NOT_FOUND,
    ERROR_PATH_NOT_FOUND: LockResult.NOT_FOUND,
    ERROR_SHARING_VIOLATION: LockResult.ALREADY_LOCKED,
    ERROR_LOCK_VIOLATION: LockResult.ALREADY_LOCKED,
    ERROR_IO_PENDING: LockResult.ALREADY_LOCKED,
}


class WindowsApiError(Exception):
    """A Windows call failed; ``code`` is the value of ``GetLastError``."""

    def __init__(self, code: int) -> None:
        super().__init__(f"Windows error {code}")
        self.code = code


class WindowsLockApi(Protocol):
    """The Windows calls the lock needs; the tests use a stand-in on Linux."""

    def open_read_shared(self, path: str) -> int:
        """Open for reading, sharing only reads; return the handle."""
        ...

    def lock_byte(self, handle: int, offset: int) -> None:
        """Lock one byte exclusively without waiting."""
        ...

    def unlock_byte(self, handle: int, offset: int) -> None:
        ...

    def close(self, handle: int) -> None:
        ...


class WindowsFileLock:
    def __init__(self, api: WindowsLockApi, handle: int) -> None:
        self._api = api
        self._handle = handle
        self._released = False

    def release(self) -> None:
        if self._released:
            return
        self._released = True
        try:
            self._api.unlock_byte(self._handle, LOCK_OFFSET)
        except WindowsApiError:
            pass  # closing the handle releases the lock as well
        finally:
            self._api.close(self._handle)


class WindowsFileLockBackend:
    def __init__(self, api: WindowsLockApi) -> None:
        self._api = api

    def acquire(self, path: Path) -> tuple[LockResult, AcquiredLock | None]:
        try:
            if not path.exists():
                return LockResult.NOT_FOUND, None
            if not path.is_file():
                return LockResult.ACCESS_DENIED, None
        except OSError:
            return LockResult.ACCESS_DENIED, None

        try:
            handle = self._api.open_read_shared(str(path))
        except WindowsApiError as exc:
            return _WINDOWS_RESULTS.get(exc.code, LockResult.ACCESS_DENIED), None
        try:
            self._api.lock_byte(handle, LOCK_OFFSET)
        except WindowsApiError as exc:
            self._api.close(handle)
            return _WINDOWS_RESULTS.get(exc.code, LockResult.ACCESS_DENIED), None
        return LockResult.SUCCESS, WindowsFileLock(self._api, handle)


if sys.platform == "win32":
    import ctypes
    from ctypes import wintypes

    _GENERIC_READ = 0x80000000
    _FILE_SHARE_READ = 0x00000001
    _OPEN_EXISTING = 3
    _FILE_ATTRIBUTE_NORMAL = 0x00000080
    _LOCKFILE_FAIL_IMMEDIATELY = 0x00000001
    _LOCKFILE_EXCLUSIVE_LOCK = 0x00000002
    _INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value

    class _Overlapped(ctypes.Structure):
        _fields_ = [
            ("Internal", ctypes.c_size_t),
            ("InternalHigh", ctypes.c_size_t),
            ("Offset", wintypes.DWORD),
            ("OffsetHigh", wintypes.DWORD),
            ("hEvent", wintypes.HANDLE),
        ]

    class Kernel32LockApi:
        """``WindowsLockApi`` with the real calls of kernel32."""

        def __init__(self) -> None:
            kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
            overlapped = ctypes.POINTER(_Overlapped)
            self._create_file = kernel32.CreateFileW
            self._create_file.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID,
                                          wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
            self._create_file.restype = wintypes.HANDLE
            self._lock_file = kernel32.LockFileEx
            self._lock_file.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD,
                                        wintypes.DWORD, overlapped]
            self._lock_file.restype = wintypes.BOOL
            self._unlock_file = kernel32.UnlockFileEx
            self._unlock_file.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, overlapped]
            self._unlock_file.restype = wintypes.BOOL
            self._close_handle = kernel32.CloseHandle
            self._close_handle.argtypes = [wintypes.HANDLE]
            self._close_handle.restype = wintypes.BOOL

        def open_read_shared(self, path: str) -> int:
            handle = self._create_file(path, _GENERIC_READ, _FILE_SHARE_READ, None, _OPEN_EXISTING,
                                       _FILE_ATTRIBUTE_NORMAL, None)
            if handle is None or handle == _INVALID_HANDLE_VALUE:
                raise WindowsApiError(ctypes.get_last_error())
            return int(handle)

        def lock_byte(self, handle: int, offset: int) -> None:
            flags = _LOCKFILE_EXCLUSIVE_LOCK | _LOCKFILE_FAIL_IMMEDIATELY
            if not self._lock_file(handle, flags, 0, 1, 0, ctypes.byref(self._at(offset))):
                raise WindowsApiError(ctypes.get_last_error())

        def unlock_byte(self, handle: int, offset: int) -> None:
            if not self._unlock_file(handle, 0, 1, 0, ctypes.byref(self._at(offset))):
                raise WindowsApiError(ctypes.get_last_error())

        def close(self, handle: int) -> None:
            self._close_handle(handle)

        @staticmethod
        def _at(offset: int) -> _Overlapped:
            return _Overlapped(Offset=offset & 0xFFFFFFFF, OffsetHigh=offset >> 32)

    default_file_lock_backend = WindowsFileLockBackend(Kernel32LockApi())
else:
    default_file_lock_backend = LinuxFileLockBackend()
