import fcntl
import os
from pathlib import Path

import pytest

from cmd_partitionscout.file_lock import LinuxFileLockBackend, LockResult
from cmd_partitionscout.project_file import ProjectFileManager


def test_free_dhd_file_can_be_opened_and_closed(tmp_path: Path) -> None:
    project_file = tmp_path / "free.dhd"
    project_file.write_bytes(b"")
    manager = ProjectFileManager(LinuxFileLockBackend())

    result = manager.open(project_file)

    assert result == LockResult.SUCCESS
    assert manager.current_file == project_file.resolve()

    manager.close()

    assert manager.current_file is None

    with project_file.open("rb") as check:
        fcntl.flock(check.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        fcntl.flock(check.fileno(), fcntl.LOCK_UN)


def test_already_locked_dhd_file_is_not_opened(tmp_path: Path) -> None:
    project_file = tmp_path / "locked.dhd"
    project_file.write_bytes(b"")

    with project_file.open("rb") as external:
        fcntl.flock(external.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        manager = ProjectFileManager(LinuxFileLockBackend())

        result = manager.open(project_file)

        assert result == LockResult.ALREADY_LOCKED
        assert manager.current_file is None


def test_missing_dhd_file_is_not_opened(tmp_path: Path) -> None:
    manager = ProjectFileManager(LinuxFileLockBackend())

    result = manager.open(tmp_path / "missing.dhd")

    assert result == LockResult.NOT_FOUND
    assert manager.current_file is None


def test_open_failure_keeps_no_partial_state(tmp_path: Path) -> None:
    directory_with_dhd_suffix = tmp_path / "directory.dhd"
    directory_with_dhd_suffix.mkdir()
    manager = ProjectFileManager(LinuxFileLockBackend())

    result = manager.open(directory_with_dhd_suffix)

    assert result == LockResult.ACCESS_DENIED
    assert manager.current_file is None


def test_replacing_file_releases_previous_file_after_new_lock_succeeds(tmp_path: Path) -> None:
    first = tmp_path / "first.dhd"
    second = tmp_path / "second.dhd"
    first.write_bytes(b"")
    second.write_bytes(b"")
    manager = ProjectFileManager(LinuxFileLockBackend())

    assert manager.open(first) == LockResult.SUCCESS
    assert manager.open(second) == LockResult.SUCCESS
    assert manager.current_file == second.resolve()

    with first.open("rb") as check:
        fcntl.flock(check.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)

    manager.close()


# --- Spec 012: LUN files ------------------------------------------------------

def _is_free(path: Path) -> bool:
    with path.open("rb") as probe:
        try:
            fcntl.flock(probe.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return False
        fcntl.flock(probe.fileno(), fcntl.LOCK_UN)
        return True


def _lun_set(tmp_path: Path) -> list[Path]:
    dhd = tmp_path / "set.dhd"
    dhd.write_bytes(bytes(512))
    luns = [tmp_path / "set.s01", tmp_path / "set.s02"]
    for path in luns:
        path.write_bytes(bytes(512))
    return [dhd, *luns]


def test_all_lun_files_are_locked_and_released(tmp_path: Path) -> None:
    paths = _lun_set(tmp_path)
    manager = ProjectFileManager(LinuxFileLockBackend())

    assert manager.open(paths[0]) == LockResult.SUCCESS
    assert [f.path.name for f in manager.current_files] == ["set.dhd", "set.s01", "set.s02"]
    assert not any(_is_free(path) for path in paths)

    manager.close()
    assert all(_is_free(path) for path in paths)
    assert manager.current_files == ()


def test_locked_lun_file_rolls_back_and_keeps_previous_file(tmp_path: Path) -> None:
    previous = tmp_path / "previous.dhd"
    previous.write_bytes(bytes(512))
    paths = _lun_set(tmp_path)
    manager = ProjectFileManager(LinuxFileLockBackend())
    assert manager.open(previous) == LockResult.SUCCESS

    with paths[2].open("rb") as external:
        fcntl.flock(external.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        result = manager.open(paths[0])

        assert result == LockResult.ALREADY_LOCKED
        assert manager.failed_path == paths[2]
        assert manager.current_file == previous.resolve()
        assert _is_free(paths[0]) and _is_free(paths[1])

    assert not _is_free(previous)
    manager.close()


@pytest.mark.skipif(os.geteuid() == 0, reason="root may read any file")
def test_unreadable_lun_file_rolls_back_and_keeps_previous_file(tmp_path: Path) -> None:
    """Spec 012 FR-003: a LUN file that cannot be read stops the opening."""
    previous = tmp_path / "previous.dhd"
    previous.write_bytes(bytes(512))
    paths = _lun_set(tmp_path)
    manager = ProjectFileManager(LinuxFileLockBackend())
    assert manager.open(previous) == LockResult.SUCCESS
    paths[2].chmod(0o000)
    try:
        result = manager.open(paths[0])

        assert result == LockResult.ACCESS_DENIED
        assert manager.failed_path == paths[2]
        assert manager.current_file == previous.resolve()
        assert _is_free(paths[0]) and _is_free(paths[1])
        assert not _is_free(previous)
    finally:
        paths[2].chmod(0o644)
        manager.close()


def test_read_only_lun_file_is_locked(tmp_path: Path) -> None:
    paths = _lun_set(tmp_path)
    paths[1].chmod(0o444)
    manager = ProjectFileManager(LinuxFileLockBackend())
    try:
        assert manager.open(paths[0]) == LockResult.SUCCESS
        assert len(manager.current_files) == 3
    finally:
        manager.close()
        paths[1].chmod(0o644)


# --- Spec 017: last_attempt ------------------------------------------------

class _FakeLock:
    def release(self) -> None:
        pass


class _FakeBackend:
    """Locks everything except the paths in ``locked``."""

    def __init__(self, locked: set[str] = frozenset()) -> None:
        self.locked = locked

    def acquire(self, path: Path):
        if path.name in self.locked:
            return LockResult.ALREADY_LOCKED, None
        return LockResult.SUCCESS, _FakeLock()


def test_last_attempt_after_success_lists_found_and_locked_files(tmp_path: Path) -> None:
    dhd = tmp_path / "set.dhd"
    dhd.write_bytes(bytes(1024))
    lun = tmp_path / "set.s01"
    lun.write_bytes(bytes(512))
    manager = ProjectFileManager(_FakeBackend())

    assert manager.last_attempt is None
    assert manager.open(dhd) == LockResult.SUCCESS

    attempt = manager.last_attempt
    assert attempt.selected_path == dhd
    assert attempt.resolved_path == dhd.resolve()
    assert attempt.extension_ok and attempt.exists and attempt.is_file
    assert attempt.file_size_bytes == 1024
    assert not attempt.already_open
    assert [item.path.name for item in attempt.found_files] == ["set.dhd", "set.s01"]
    assert [path.name for path in attempt.locked_files] == ["set.dhd", "set.s01"]
    assert attempt.result == LockResult.SUCCESS
    assert attempt.failed_path is None

    manager.close()
    assert manager.last_attempt is attempt


def test_last_attempt_with_wrong_extension(tmp_path: Path) -> None:
    manager = ProjectFileManager(_FakeBackend())

    assert manager.open(tmp_path / "file.txt") == LockResult.INVALID_EXTENSION

    attempt = manager.last_attempt
    assert not attempt.extension_ok
    assert attempt.resolved_path is None
    assert attempt.exists is None and attempt.is_file is None
    assert attempt.found_files == () and attempt.locked_files == ()


def test_last_attempt_for_missing_file_and_directory(tmp_path: Path) -> None:
    manager = ProjectFileManager(_FakeBackend())

    assert manager.open(tmp_path / "missing.dhd") == LockResult.NOT_FOUND
    assert manager.last_attempt.exists is False
    assert manager.last_attempt.failed_path == (tmp_path / "missing.dhd").resolve()

    folder = tmp_path / "folder.dhd"
    folder.mkdir()
    assert manager.open(folder) == LockResult.ACCESS_DENIED
    assert manager.last_attempt.exists is True
    assert manager.last_attempt.is_file is False


def test_last_attempt_when_lun_file_is_locked(tmp_path: Path) -> None:
    dhd = tmp_path / "set.dhd"
    dhd.write_bytes(bytes(1024))
    (tmp_path / "set.s01").write_bytes(bytes(512))
    (tmp_path / "set.s02").write_bytes(bytes(512))
    manager = ProjectFileManager(_FakeBackend({"set.s02"}))

    assert manager.open(dhd) == LockResult.ALREADY_LOCKED

    attempt = manager.last_attempt
    assert [path.name for path in attempt.locked_files] == ["set.dhd", "set.s01"]
    assert attempt.failed_path.name == "set.s02"
    assert len(attempt.found_files) == 3
    assert manager.current_file is None


def test_last_attempt_when_same_file_is_opened_again(tmp_path: Path) -> None:
    dhd = tmp_path / "set.dhd"
    dhd.write_bytes(bytes(1024))
    (tmp_path / "set.s01").write_bytes(bytes(512))
    manager = ProjectFileManager(_FakeBackend())
    manager.open(dhd)
    files = manager.current_files

    assert manager.open(dhd) == LockResult.SUCCESS

    attempt = manager.last_attempt
    assert attempt.already_open
    assert attempt.found_files == files
    assert attempt.locked_files == ()
    assert attempt.file_size_bytes == 1024
