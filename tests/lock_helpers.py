"""Locks for the tests with the real backend of the system (Spec 040, research R4)."""

from __future__ import annotations

import os
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import pytest

from cmd_partitionscout.file_lock import LockResult, default_file_lock_backend


def _reads_any_file() -> bool:
    return sys.platform != "win32" and os.geteuid() == 0


# For tests that take the read permission away with ``chmod(0o000)``.
needs_unreadable_files = pytest.mark.skipif(
    sys.platform == "win32" or _reads_any_file(),
    reason="chmod entzieht unter Windows und für root kein Leserecht",
)


@contextmanager
def locked_by_other(path: Path) -> Iterator[None]:
    """Hold a lock as a second instance of the application would."""
    result, lock = default_file_lock_backend.acquire(path)
    assert result == LockResult.SUCCESS and lock is not None, f"{path.name}: {result}"
    try:
        yield
    finally:
        lock.release()


def is_locked(path: Path) -> bool:
    """Whether someone holds a lock on ``path``; the check itself leaves none behind."""
    result, lock = default_file_lock_backend.acquire(path)
    if lock is not None:
        lock.release()
        return False
    assert result == LockResult.ALREADY_LOCKED, f"{path.name}: {result}"
    return True
