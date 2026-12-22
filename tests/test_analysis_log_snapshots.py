"""Snapshots of the whole analysis log (Spec 031 FR-005, research R4).

Before ``analysis_log`` is split into a package, these snapshots pin its
complete visible content for every real scenario, the aborted openings and a
few synthetic cases: every step and entry with severity, values, jump target
and glossary explanation, plus the plain text and the Markdown export. The
split must not change a single character.

Folders differ from run to run; they are replaced by ``<ordner>``.
"""

from __future__ import annotations

import dataclasses
from datetime import datetime
from pathlib import Path

import pytest

import real_images
from cmd_partitionscout.analysis_log import (
    AnalysisLog,
    LogEntry,
    LogStep,
    LogTarget,
    build_failed_open_log,
    build_open_log,
    log_to_markdown,
    log_to_text,
)
from cmd_partitionscout.disk_set_analysis import analyse_disk_set
from cmd_partitionscout.file_lock import LockResult
from cmd_partitionscout.partition_model import PartitionTableResult
from cmd_partitionscout.project_file import ProjectFileManager
from lun_fixtures import CMD_HD_SIGNATURE, build_dhd, system, write_lun
from snapshots import assert_matches_snapshot
from test_analysis_log import OPENED_AT, FakeBackend

FOLDER = "<ordner>"
# Text and Markdown follow from the log; three real scenarios with hints,
# errors and several disks pin them, the others only the log itself.
EXPORTED_SCENARIOS = {"klein", "hinter_dateiende", "luns_grenze"}


def _replace_folder(value: object, folder: str) -> object:
    """Replace the folder in all texts; times become ISO text for JSON."""
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, str):
        # The snapshots hold "/" behind the folder, on Windows too; Markdown doubles the backslashes.
        escaped = folder.replace("\\", "\\\\")
        for text, separator in ((escaped, "\\\\"), (folder, "\\")):
            value = value.replace(text + separator, FOLDER + "/").replace(text, FOLDER)
        return value
    if isinstance(value, dict):
        return {key: _replace_folder(item, folder) for key, item in value.items()}
    if isinstance(value, list):
        return [_replace_folder(item, folder) for item in value]
    return value


def _target(target) -> list | None:
    return None if target is None else [target.kind, target.value]


def _compact(log: AnalysisLog) -> dict[str, object]:
    """The log with one line per step and entry, so that the snapshots stay small."""
    return {
        "file": [log.file_name, str(log.file_path), log.opened_at.isoformat(), log.success],
        "counts": [log.entry_count, log.hint_count, log.error_count],
        "steps": [
            {
                "step": " | ".join([str(step.number), step.title, step.result, step.values, step.own_severity,
                                    step.severity, f"skipped={step.skipped}",
                                    f"expanded={step.expanded_initially}",
                                    f"hints={step.hint_count}", f"errors={step.error_count}"]),
                "explanations": list(step.explanations),
                "entries": [
                    " | ".join([entry.number, entry.severity, entry.text, entry.values,
                                str(_target(entry.target)), *entry.explanations])
                    for entry in step.entries
                ],
            }
            for step in log.steps
        ],
    }


def snapshot_of(log: AnalysisLog, folder: Path, exports: bool = True) -> object:
    """Everything the user can see of a log, without the run-specific folder.

    ``exports=False`` leaves out the plain text and Markdown, which follow from
    the log; the catalog of damaged images (Spec 025) uses it to keep the
    snapshots small, the other cases pin the exports.
    """
    data = _compact(log)
    if exports:
        data["text"] = log_to_text(log).splitlines()
        data["markdown"] = log_to_markdown(log).splitlines()
    return _replace_folder(data, str(folder))


def _opened_log(dhd: Path, backend: FakeBackend | None = None) -> AnalysisLog:
    manager = ProjectFileManager(backend or FakeBackend())
    assert manager.open(dhd) == LockResult.SUCCESS
    analysis = analyse_disk_set(manager.current_file, manager.current_files)
    return analysis.open_log(manager.last_attempt, OPENED_AT)


def test_folder_is_replaced_in_windows_paths_too() -> None:
    folder = "C:\\Temp\\x"
    texts = [folder + "\\a.dhd", "C:\\\\Temp\\\\x\\\\a.dhd", folder]
    assert _replace_folder(texts, folder) == ["<ordner>/a.dhd", "<ordner>/a.dhd", "<ordner>"]


def test_compact_form_covers_every_field_of_the_log() -> None:
    """A new field of the log model would otherwise be missing from the snapshots."""
    assert [f.name for f in dataclasses.fields(AnalysisLog)] == [
        "file_name", "file_path", "opened_at", "success", "steps"]
    assert [f.name for f in dataclasses.fields(LogStep)] == [
        "number", "title", "result", "values", "own_severity", "entries", "skipped", "explanations"]
    assert [f.name for f in dataclasses.fields(LogEntry)] == [
        "number", "severity", "text", "values", "target", "explanations"]
    assert [f.name for f in dataclasses.fields(LogTarget)] == ["kind", "value"]


@pytest.mark.parametrize("name", real_images.scenario_names())
def test_log_of_real_scenario_is_unchanged(real_image, name: str) -> None:
    image = real_image(name)
    log = _opened_log(image.path)
    snapshot = snapshot_of(log, image.path.parent, exports=name in EXPORTED_SCENARIOS)
    assert_matches_snapshot(f"analysis_log-{name}", snapshot)


def _failed_log(path: Path, backend: FakeBackend, still_open: Path | None) -> AnalysisLog:
    manager = ProjectFileManager(backend)
    assert manager.open(path) != LockResult.SUCCESS
    return build_failed_open_log(manager.last_attempt, "Meldung", still_open, OPENED_AT)


def _lun_set(folder: Path) -> Path:
    dhd = build_dhd(folder / "set.dhd", 8)
    write_lun(dhd, 0, 1, 512)
    write_lun(dhd, 0, 2, 512)
    return dhd


ABORTED = {
    "falsche_endung": lambda folder: (folder / "a.txt", FakeBackend()),
    "nicht_gefunden": lambda folder: (folder / "fehlt.dhd", FakeBackend()),
    "lun_gesperrt": lambda folder: (_lun_set(folder), FakeBackend({"set.s02"})),
    "dhd_gesperrt": lambda folder: (_lun_set(folder), FakeBackend({"set.dhd"})),
    "kein_zugriff": lambda folder: (_lun_set(folder), FakeBackend(denied={"set.s02"})),
}


@pytest.mark.parametrize("reason", sorted(ABORTED))
@pytest.mark.parametrize("still_open", [False, True])
def test_log_of_aborted_opening_is_unchanged(tmp_path: Path, reason: str, still_open: bool) -> None:
    path, backend = ABORTED[reason](tmp_path)
    log = _failed_log(path, backend, tmp_path / "andere.dhd" if still_open else None)
    suffix = "-weiter_offen" if still_open else ""
    assert_matches_snapshot(f"analysis_log-abgebrochen-{reason}{suffix}", snapshot_of(log, tmp_path))


def test_log_of_folder_with_dhd_name_is_unchanged(tmp_path: Path) -> None:
    folder = tmp_path / "ordner.dhd"
    folder.mkdir()
    log = _failed_log(folder, FakeBackend(), None)
    assert_matches_snapshot("analysis_log-abgebrochen-ordner", snapshot_of(log, tmp_path))


# --- synthetic cases for paths no real image takes (research.md "Ausgangslage") ---

def _synthetic_parts(tmp_path: Path):
    dhd = build_dhd(tmp_path / "s.dhd", 64, partitions=[system(16)], drive_map=[(0, 0, 0)], table_end=64)
    manager = ProjectFileManager(FakeBackend())
    assert manager.open(dhd) == LockResult.SUCCESS
    return manager, analyse_disk_set(manager.current_file, manager.current_files)


def test_log_without_readable_configuration_block_is_unchanged(tmp_path: Path) -> None:
    """``build_open_log`` with a signature but no configuration block.

    ``analyse_disk_set`` reads the block from the same 512 bytes as the
    signature, so a real file cannot get here; the step is called directly.
    """
    manager, analysis = _synthetic_parts(tmp_path)
    log = build_open_log(manager.last_attempt, analysis.cmd_hd_result, None, None,
                         analysis.partition_table_result, analysis.layouts, analysis.parts_by_disk, OPENED_AT)
    assert_matches_snapshot("analysis_log-synthetisch-ohne_konfigurationsblock", snapshot_of(log, tmp_path))


def test_log_without_read_partition_table_is_unchanged(tmp_path: Path) -> None:
    """``build_open_log`` with a signature but without a read partition table (called directly, as above)."""
    manager, analysis = _synthetic_parts(tmp_path)
    log = build_open_log(manager.last_attempt, analysis.cmd_hd_result, analysis.dev_block, analysis.drive_map,
                         None, analysis.layouts, analysis.parts_by_disk, OPENED_AT)
    assert_matches_snapshot("analysis_log-synthetisch-ohne_partitionstabelle", snapshot_of(log, tmp_path))


def test_log_with_table_location_behind_end_without_dev_block_is_unchanged(tmp_path: Path) -> None:
    """Location of the table behind the end of the file and no configuration block for the value at $5E6."""
    manager, analysis = _synthetic_parts(tmp_path)
    table = dataclasses.replace(analysis.partition_table_result, location=None)
    assert isinstance(table, PartitionTableResult)
    log = build_open_log(manager.last_attempt, analysis.cmd_hd_result, None, None,
                         table, analysis.layouts, analysis.parts_by_disk, OPENED_AT)
    assert_matches_snapshot("analysis_log-synthetisch-tabelle_hinter_dateiende_ohne_block", snapshot_of(log, tmp_path))


def test_log_of_a_reopened_file_is_unchanged(tmp_path: Path) -> None:
    dhd = build_dhd(tmp_path / "a.dhd", 64, drive_map=[(0, 0, 0), (0, 1, 64)], table_end=72)
    write_lun(dhd, 0, 1, 8 * 512)
    manager = ProjectFileManager(FakeBackend())
    for _ in range(2):
        assert manager.open(dhd) == LockResult.SUCCESS
        analysis = analyse_disk_set(manager.current_file, manager.current_files)
    log = analysis.open_log(manager.last_attempt, OPENED_AT)
    assert_matches_snapshot("analysis_log-synthetisch-erneut_geoeffnet", snapshot_of(log, tmp_path))


def test_log_with_two_further_signatures_is_unchanged(tmp_path: Path) -> None:
    dhd = build_dhd(tmp_path / "s.dhd", 3 * 128 + 64, partitions=[system(16)], drive_map=[(0, 0, 0)])
    data = bytearray(dhd.read_bytes())
    for x_blocks in (128, 256):
        offset = x_blocks * 512 + 0x5F0
        data[offset:offset + len(CMD_HD_SIGNATURE)] = CMD_HD_SIGNATURE
    dhd.write_bytes(data)
    log = _opened_log(dhd)
    assert_matches_snapshot("analysis_log-synthetisch-zwei_weitere_signaturen", snapshot_of(log, tmp_path))


def test_log_of_configuration_block_without_address_fields_is_unchanged(tmp_path: Path) -> None:
    """Fields $5E1, $5E2 and $5E6 missing from the configuration block (called directly, as above)."""
    manager, analysis = _synthetic_parts(tmp_path)
    dev_block = analysis.dev_block
    assert dev_block is not None
    fields = tuple(item for item in dev_block.fields if item.offset not in (0x5E1, 0x5E2, 0x5E6))
    dev_block = dataclasses.replace(dev_block, fields=fields)
    log = build_open_log(manager.last_attempt, analysis.cmd_hd_result, dev_block, analysis.drive_map,
                         analysis.partition_table_result, analysis.layouts, analysis.parts_by_disk, OPENED_AT)
    assert_matches_snapshot("analysis_log-synthetisch-ohne_adressfelder", snapshot_of(log, tmp_path))
