"""Evaluation of a disk set without Qt (``analyse_disk_set``)."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from cmd_partitionscout.disk_set import find_lun_files
from cmd_partitionscout.disk_set_analysis import analyse_disk_set
from cmd_partitionscout.file_lock import LockResult
from cmd_partitionscout.project_file import ProjectFileManager
from lun_fixtures import build_dhd, system, write_lun
from test_analysis_log import TITLES, FakeBackend

OPENED_AT = datetime(2026, 12, 17, 12, 0, 0)


def _analyse(dhd: Path):
    return analyse_disk_set(dhd, find_lun_files(dhd))


def test_without_signature_nothing_behind_the_search_is_read(tmp_path: Path) -> None:
    dhd = build_dhd(tmp_path / "a.dhd", 64, signature=False)
    analysis = _analyse(dhd)
    assert analysis.cmd_hd_result.signature_offset_bytes is None
    assert analysis.dev_block is None
    assert analysis.drive_map is None
    assert analysis.partition_table_result is None
    assert not analysis.has_partition_table
    assert analysis.partitions == () and analysis.deleted == ()
    assert [layout.file_name for layout in analysis.layouts] == ["a.dhd"]
    assert analysis.placements == {}


def test_invalid_table_gives_no_partitions(tmp_path: Path) -> None:
    # The table sector points far behind the end of the file.
    dhd = build_dhd(tmp_path / "a.dhd", 64, partitions=[system(16)], drive_map=[(0, 0, 0)],
                    table_end=64, config={0x5E6: b"\xff\xff"})
    analysis = _analyse(dhd)
    assert analysis.dev_block is not None and analysis.drive_map is not None
    assert analysis.partition_table_result is not None
    assert analysis.partition_table_result.status != "success"
    assert not analysis.has_partition_table
    assert analysis.partitions == () and analysis.deleted == ()


def test_valid_table_is_split_over_the_disks(tmp_path: Path) -> None:
    dhd = build_dhd(tmp_path / "a.dhd", 64, partitions=[system(16), (0x01, "NATIVE", 16, 80)],
                    drive_map=[(0, 0, 0), (0, 1, 64)], table_end=128)
    write_lun(dhd, 0, 1, 64 * 512)
    analysis = _analyse(dhd)
    assert analysis.has_partition_table
    assert analysis.partitions == analysis.partition_table_result.partitions
    assert analysis.deleted == analysis.partition_table_result.deleted
    assert [(layout.scsi_id, layout.lun) for layout in analysis.layouts] == [(0, 0), (0, 1)]
    # The native partition runs over the border from LUN 0 into LUN 1.
    native = analysis.partitions[1].partition_id
    disks = {index for index, parts in analysis.parts_by_disk.items()
             if any(part.partition.partition_id == native for part in parts)}
    assert disks == {0, 1}


def test_open_log_is_built_from_the_analysis(tmp_path: Path) -> None:
    dhd = build_dhd(tmp_path / "a.dhd", 64, partitions=[system(16)], drive_map=[(0, 0, 0)], table_end=64)
    manager = ProjectFileManager(FakeBackend())
    assert manager.open(dhd) == LockResult.SUCCESS
    analysis = analyse_disk_set(manager.current_file, manager.current_files)
    log = analysis.open_log(manager.last_attempt, OPENED_AT)
    assert [step.title for step in log.steps] == TITLES
    assert log.opened_at == OPENED_AT
    manager.close()
