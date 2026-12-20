"""Opening and locking a DHD file with all its LUN files.

Spec 017: The analysis log (``analysis_log.py``) describes this evaluation
step by step. Any change here must be reflected there (see CLAUDE.md).
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, Protocol

from cmd_partitionscout.disk_set import LunFile, find_lun_files
from cmd_partitionscout.file_lock import (
    AcquiredLock,
    LockResult,
    default_file_lock_backend,
)


class FileLockBackend(Protocol):
    def acquire(self, path: Path) -> tuple[LockResult, AcquiredLock | None]:
        ...


@dataclass(frozen=True)
class OpenAttempt:
    """What one call of ``ProjectFileManager.open`` did (Spec 017, data-model.md).

    ``None`` in ``exists``/``is_file``/``file_size_bytes`` means "not
    checked". When the same file is opened again nothing is searched or
    locked: ``found_files`` are the files kept from the first opening and
    ``locked_files`` is empty.
    """

    selected_path: Path
    resolved_path: Path | None
    extension_ok: bool
    exists: bool | None
    is_file: bool | None
    file_size_bytes: int | None
    already_open: bool
    found_files: tuple[LunFile, ...]
    locked_files: tuple[Path, ...]
    result: LockResult
    failed_path: Path | None


class ProjectFileManager:
    """Holds the open DHD file and the locks of it and all its LUN files.

    Opening locks the ``.dhd`` and every LUN file found next to it (Spec 012
    FR-002/FR-003) or nothing at all: on a failure all locks of this attempt
    are released, the previous state stays and ``failed_path`` names the file.
    """

    def __init__(self, lock_backend: FileLockBackend | None = None) -> None:
        self._lock_backend = lock_backend or default_file_lock_backend
        self._current_file: Path | None = None
        self._current_files: tuple[LunFile, ...] = ()
        self._current_locks: list[AcquiredLock] = []
        self._failed_path: Path | None = None
        self._last_attempt: OpenAttempt | None = None

    @property
    def current_file(self) -> Path | None:
        return self._current_file

    @property
    def current_files(self) -> tuple[LunFile, ...]:
        """The locked files: the ``.dhd`` first, then its LUN files."""
        return self._current_files

    @property
    def failed_path(self) -> Path | None:
        """File that made the last ``open`` fail, if any."""
        return self._failed_path

    @property
    def last_attempt(self) -> OpenAttempt | None:
        """The last call of ``open``; ``close`` keeps it (Spec 017)."""
        return self._last_attempt

    def open(self, path: str | Path) -> LockResult:
        self._failed_path = None
        selected_path = Path(path)

        def finish(result: LockResult, **values: Any) -> LockResult:
            # Defaults for every step not reached; ``values`` holds what was checked.
            attempt = OpenAttempt(
                selected_path=selected_path,
                resolved_path=None,
                extension_ok=True,
                exists=None,
                is_file=None,
                file_size_bytes=None,
                already_open=False,
                found_files=(),
                locked_files=(),
                result=result,
                failed_path=self._failed_path,
            )
            self._last_attempt = replace(attempt, **values)
            return result

        if selected_path.suffix.lower() != ".dhd":
            return finish(LockResult.INVALID_EXTENSION, extension_ok=False)

        resolved_path = selected_path.expanduser().resolve(strict=False)

        if self._current_file == resolved_path:
            files = self._current_files
            return finish(
                LockResult.SUCCESS,
                resolved_path=resolved_path,
                exists=True,
                is_file=True,
                file_size_bytes=files[0].size_bytes if files else None,
                already_open=True,
                found_files=files,
            )

        if not resolved_path.exists():
            self._failed_path = resolved_path
            return finish(LockResult.NOT_FOUND, resolved_path=resolved_path, exists=False)
        if not resolved_path.is_file():
            self._failed_path = resolved_path
            return finish(
                LockResult.ACCESS_DENIED, resolved_path=resolved_path, exists=True, is_file=False
            )

        files = find_lun_files(resolved_path)
        checked = dict(
            resolved_path=resolved_path,
            exists=True,
            is_file=True,
            file_size_bytes=files[0].size_bytes,
            found_files=files,
        )
        new_locks: list[AcquiredLock] = []
        locked: list[Path] = []
        for lun_file in files:
            result, new_lock = self._lock_backend.acquire(lun_file.path)
            if result != LockResult.SUCCESS or new_lock is None:
                for lock in new_locks:
                    lock.release()
                self._failed_path = lun_file.path
                return finish(result, locked_files=tuple(locked), **checked)
            new_locks.append(new_lock)
            locked.append(lun_file.path)

        self._release_current()
        self._current_locks = new_locks
        self._current_files = files
        self._current_file = resolved_path
        return finish(LockResult.SUCCESS, locked_files=tuple(locked), **checked)

    def _release_current(self) -> None:
        for lock in self._current_locks:
            lock.release()
        self._current_locks = []

    def close(self) -> None:
        self._release_current()
        self._current_files = ()
        self._current_file = None
