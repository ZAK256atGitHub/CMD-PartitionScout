"""Analysis log model (Spec 017, contracts/analysis-log.md)."""

from __future__ import annotations

import builtins
import io
import re
from datetime import datetime
from pathlib import Path

import pytest

from cmd_partitionscout.analysis_log import (
    ERROR,
    GLOSSARY,
    HINT,
    INFO,
    TARGET_DISK,
    TARGET_FIELD,
    TARGET_PARTITION,
    TARGET_SLOT,
    AnalysisLog,
    LogEntry,
    LogStep,
    LogTarget,
    build_failed_open_log,
    build_open_log,
    log_to_text,
)
from cmd_partitionscout.dev_block import SEVERITY_ERROR, build_drive_rows
from cmd_partitionscout.dhd_analysis import CMD_HD_SIGNATURE, find_cmd_hd_signature
from cmd_partitionscout.disk_set import (
    BLOCK_SIZE,
)
from cmd_partitionscout.disk_set_analysis import analyse_disk_set
from cmd_partitionscout.file_lock import LockResult
from cmd_partitionscout.partition_table import overlapping_pairs, read_partition_table
from cmd_partitionscout.project_file import ProjectFileManager
from log_coverage import assert_view_hints_in_log
from lun_fixtures import build_dhd, system, write_lun

OPENED_AT = datetime(2026, 12, 12, 14, 3, 27)
TITLES = [
    "Datei prüfen",
    "Zugehörige LUN-Dateien suchen",
    "Dateien sperren",
    "CMD-HD-Signatur suchen",
    "Konfigurationsblock lesen",
    "Laufwerkstabelle auswerten",
    "Partitionstabelle lesen",
    "Datenträger anordnen",
    "Partitionen den Datenträgern zuordnen",
    "Ergebnis",
]


class _Lock:
    def release(self) -> None:
        pass


class FakeBackend:
    def __init__(self, locked: set[str] = frozenset(), denied: set[str] = frozenset()) -> None:
        self.locked = locked
        self.denied = denied

    def acquire(self, path: Path):
        if path.name in self.locked:
            return LockResult.ALREADY_LOCKED, None
        if path.name in self.denied:
            return LockResult.ACCESS_DENIED, None
        return LockResult.SUCCESS, _Lock()


def analyse(dhd: Path, manager: ProjectFileManager | None = None):
    """Evaluation of the app (``analyse_disk_set``); returns the log and its sources."""
    manager = manager or ProjectFileManager(FakeBackend())
    assert manager.open(dhd) == LockResult.SUCCESS
    analysis = analyse_disk_set(manager.current_file, manager.current_files)
    log = analysis.open_log(manager.last_attempt, OPENED_AT)
    return log, dict(dev_block=analysis.dev_block, table=analysis.partition_table_result,
                     layouts=analysis.layouts, parts=analysis.parts_by_disk, placements=analysis.placements)


def step(log: AnalysisLog, title: str) -> LogStep:
    return next(item for item in log.steps if item.title == title)


def all_items(log: AnalysisLog):
    for item in log.steps:
        yield item
        yield from item.entries


# --- model (T010) ----------------------------------------------------------

def test_step_severity_counts_and_expansion() -> None:
    entries = (
        LogEntry("1.1", INFO, "a"),
        LogEntry("1.2", HINT, "b"),
        LogEntry("1.3", HINT, "c"),
    )
    plain = LogStep(1, "T", "R", entries=entries)
    assert plain.severity == HINT and plain.hint_count == 2 and plain.error_count == 0
    assert not plain.expanded_initially
    failed = LogStep(2, "T", "R", own_severity=ERROR, entries=entries[:1])
    assert failed.severity == ERROR and failed.expanded_initially

    log = AnalysisLog("a.dhd", Path("a.dhd"), OPENED_AT, True, (plain, failed))
    assert log.entry_count == 2 + 3 + 1
    assert log.hint_count == 2 and log.error_count == 1


# --- steps of a successful opening (T011) ----------------------------------

def test_steps_of_synthetic_set(tmp_path: Path) -> None:
    dhd = build_dhd(
        tmp_path / "set.dhd", 64,
        partitions=[system(16), (0x01, "GAMES", 16, 40)],
        drive_map=[(0, 0, 0), (0, 1, 64)], table_end=72,
    )
    write_lun(dhd, 0, 1, 8 * 512)
    log, _ = analyse(dhd)

    assert log.success and log.file_name == "set.dhd"
    assert [item.title for item in log.steps] == TITLES
    assert [item.number for item in log.steps] == list(range(1, 11))
    for item in log.steps:
        assert [entry.number for entry in item.entries] == [
            f"{item.number}.{index}" for index in range(1, len(item.entries) + 1)
        ]

    search = step(log, "Zugehörige LUN-Dateien suchen")
    names = [entry.text for entry in search.entries]
    assert any(text.startswith("set.dhd: ID 0 / LUN 0") for text in names)
    assert any(text.startswith("set.s01: ID 0 / LUN 1") for text in names)
    assert "keine Datei" in names[-1]
    assert [entry.text for entry in step(log, "Dateien sperren").entries] == [
        "set.dhd wurde gesperrt.", "set.s01 wurde gesperrt.",
    ]

    signature = step(log, "CMD-HD-Signatur suchen")
    hit = next(entry for entry in signature.entries if "Signatur gefunden" in entry.text)
    assert hit.target == LogTarget(TARGET_FIELD, 0x5F0)
    assert "Datei $0005F0" in hit.values
    assert signature.severity == INFO

    drive_map = step(log, "Laufwerkstabelle auswerten")
    assert len(drive_map.entries) == 56
    assert [entry.target for entry in drive_map.entries] == [LogTarget(TARGET_SLOT, n) for n in range(56)]
    assert "übernommen" in drive_map.entries[0].text
    assert "Endmarke" in drive_map.entries[2].text and "Block 72" in drive_map.entries[2].text
    assert all("hinter der Endmarke" in entry.text for entry in drive_map.entries[3:])

    table = step(log, "Partitionstabelle lesen")
    texts = [entry.text for entry in table.entries]
    assert "Sektor 0 gelesen; Ende der Kette." in texts
    assert any("Partition 1 „GAMES“, Typ Native" in text and "übernommen" in text for text in texts)
    assert "6 leere Einträge in Sektor 0 übersprungen." in texts
    assert any(entry.target and entry.target.kind == TARGET_PARTITION for entry in table.entries)

    layout = step(log, "Datenträger anordnen")
    assert layout.entries[0].target == LogTarget(TARGET_DISK, 0)
    assert "Laufwerkstabelle" in layout.entries[1].text

    assert step(log, "Ergebnis").result.startswith("Angezeigt werden 2 Datenträger und 2 Partitionen")


def test_values_stay_out_of_the_text(tmp_path: Path) -> None:
    dhd = build_dhd(tmp_path / "a.dhd", 64, partitions=[system(16)], drive_map=[(0, 0, 0)], table_end=64)
    log, _ = analyse(dhd)
    for item in all_items(log):
        text = item.text if isinstance(item, LogEntry) else f"{item.title} {item.result}"
        assert "$" not in text, text
        assert not re.search(r"\b55\b.*(Geräte|Laufwerke)", text), text
    values = [item.values for item in all_items(log) if item.values]
    assert any(re.search(r"Datei \$[0-9A-F]{6}", value) for value in values)
    assert any(re.fullmatch(r"\$05[0-9A-F]{2} · Byte \$[0-9A-F]{2} · Block \d+", value) for value in values)


def test_glossary_terms_are_explained_once_at_first_use(tmp_path: Path) -> None:
    dhd = build_dhd(tmp_path / "a.dhd", 64, partitions=[system(16)], drive_map=[(0, 0, 0)], table_end=64)
    log, _ = analyse(dhd)
    explained = [text.split(":")[0] for item in all_items(log) for text in item.explanations]
    assert len(explained) == len(set(explained))
    assert {"Slot", "Signatur", "Partition", "Laufwerkstabelle"} <= set(explained)
    assert set(explained) <= set(GLOSSARY)
    first_slot = next(item for item in all_items(log) if any(t.startswith("Slot:") for t in item.explanations))
    assert "Slot" in first_slot.text


def test_without_signature_steps_are_skipped(tmp_path: Path) -> None:
    dhd = build_dhd(tmp_path / "plain.dhd", 64, signature=False)
    log, _ = analyse(dhd)

    assert [item.title for item in log.steps] == TITLES
    signature = step(log, "CMD-HD-Signatur suchen")
    assert signature.severity == ERROR and "Schritte 5 bis 7 und 9" in signature.result
    for title in (TITLES[4], TITLES[5], TITLES[6], TITLES[8]):
        assert step(log, title).skipped and step(log, title).result.startswith("Übersprungen:")
    assert not step(log, "Datenträger anordnen").skipped


def test_many_failed_signature_positions_are_combined(tmp_path: Path) -> None:
    dhd = tmp_path / "big.dhd"
    dhd.write_bytes(bytes(128 * 512 * 120))
    log, _ = analyse(dhd)
    entries = step(log, "CMD-HD-Signatur suchen").entries
    assert len(entries) == 2
    assert entries[1].text.startswith("Stellen X = 0 bis X = ")
    assert "(120 Stellen)" in entries[1].text

    small = tmp_path / "small.dhd"
    small.write_bytes(bytes(128 * 512 * 3))
    entries = step(analyse(small)[0], "CMD-HD-Signatur suchen").entries
    assert [entry.text for entry in entries[1:]] == [
        "Stelle X = 0: keine Signatur.", "Stelle X = 128: keine Signatur.", "Stelle X = 256: keine Signatur.",
    ]


def test_broken_partition_chain_names_stop_offset(tmp_path: Path) -> None:
    dhd = build_dhd(tmp_path / "a.dhd", 64, partitions=[system(16)], drive_map=[(0, 0, 0)], table_end=64)
    data = bytearray(dhd.read_bytes())
    data[0x800:0x802] = b"\x02\x01"   # link to track 2: invalid
    dhd.write_bytes(data)
    log, _ = analyse(dhd)

    table = step(log, "Partitionstabelle lesen")
    assert table.severity == ERROR and table.expanded_initially
    assert table.entries[-1].severity == ERROR
    assert table.entries[-1].values == "Datei $000800"
    assert step(log, "Partitionen den Datenträgern zuordnen").skipped


def test_reopening_same_file_reuses_files_and_locks(tmp_path: Path) -> None:
    dhd = build_dhd(tmp_path / "a.dhd", 64, drive_map=[(0, 0, 0), (0, 1, 64)], table_end=72)
    write_lun(dhd, 0, 1, 8 * 512)
    manager = ProjectFileManager(FakeBackend())
    analyse(dhd, manager)
    log, _ = analyse(dhd, manager)

    assert "bereits geöffnet" in step(log, "Zugehörige LUN-Dateien suchen").result
    lock = step(log, "Dateien sperren")
    assert lock.result.startswith("Die Dateien sind bereits gesperrt")
    assert [entry.text for entry in lock.entries] == ["a.dhd ist bereits gesperrt.", "a.s01 ist bereits gesperrt."]
    assert [item.title for item in log.steps] == TITLES


def test_building_the_log_reads_no_file(tmp_path: Path, monkeypatch) -> None:
    dhd = build_dhd(tmp_path / "a.dhd", 64, partitions=[system(16)], drive_map=[(0, 0, 0)], table_end=64)
    manager = ProjectFileManager(FakeBackend())
    manager.open(dhd)
    _, sources = analyse(dhd, manager)
    cmd = find_cmd_hd_signature(dhd)
    opened = []
    monkeypatch.setattr(builtins, "open", lambda *args, **kwargs: opened.append(args) or io.BytesIO())
    monkeypatch.setattr(Path, "open", lambda *args, **kwargs: opened.append(args) or io.BytesIO())
    build_open_log(manager.last_attempt, cmd, sources["dev_block"], None, sources["table"],
                   sources["layouts"], sources["parts"], OPENED_AT)
    assert opened == []


# --- real data (SC-001, SC-002) --------------------------------------------

def test_real_viele_luns_dhd_alone(real_dhd_alone) -> None:
    # Spec 024: rebuild of the former drive56 set, DHD file without its LUN files.
    log, _ = analyse(real_dhd_alone("viele_luns"))
    assert [item.title for item in log.steps] == TITLES
    drive_map = step(log, "Laufwerkstabelle auswerten")
    assert len(drive_map.entries) == 56
    assert "Endmarke" in drive_map.entries[55].text and "Block 3160064" in drive_map.entries[55].text
    assert drive_map.result == "55 Laufwerke übernommen; Tabellenende bei Block 3160064."
    assert "X = 384" in step(log, "CMD-HD-Signatur suchen").result


def test_real_leer(real_image) -> None:
    # Spec 021: empty disk formatted by HD-DOS in VICE.
    log, _ = analyse(real_image("leer").path)
    entries = step(log, "Laufwerkstabelle auswerten").entries
    assert "Endmarke" in entries[1].text and "Block 65536" in entries[1].text
    assert all("hinter der Endmarke – ignoriert" in entry.text for entry in entries[2:])


def test_real_hinter_dateiende_names_the_not_stored_area(real_image) -> None:
    # Spec 025 (Befund B1a): the drive map reaches block 16384, the file only 2048 blocks;
    # the graphic shows the rest grey, the log says so as info, not as a new hint.
    log, _ = analyse(real_image("hinter_dateiende").path)
    disk = step(log, "Datenträger anordnen").entries[0]
    assert disk.severity == INFO
    assert "Die Datei enthält nur 2048 Blöcke (1 MB); dahinter ist der Bereich nicht gespeichert" in disk.text
    assert any(t.startswith("nicht gespeichert:") for item in all_items(log) for t in item.explanations)
    assert log.hint_count == 1  # unchanged: only partition 2 reaching past the file end


def test_real_hinter_dateiende_names_file_and_block(real_image) -> None:
    # Spec 028 US1: the hint names the file and the block; the old part "reicht über das Ende der"
    # stays, so the expected hints of the scenario remain valid.
    log, sources = analyse(real_image("hinter_dateiende").path)
    hints = [e for e in step(log, "Partitionstabelle lesen").entries if e.severity == HINT]
    d81 = next(p for p in sources["table"].partitions if p.partition_name == "D81")
    assert [e.target for e in hints] == [LogTarget(TARGET_PARTITION, d81.partition_id)]
    assert hints[0].text.endswith(
        "– übernommen. Sie reicht über das Ende der Datei hinter_dateiende.dhd hinaus (ab Block 2048).")
    assert "reicht über das Ende der" in hints[0].text
    assert not any(t.startswith("nicht erreichbar:") for item in all_items(log) for t in item.explanations)


@pytest.mark.parametrize("missing, expected", [
    # Spec 028 US2: same kind of hint for a missing disk in the middle and at the end of the drive map.
    ("s10", [("GRENZE", 8192), ("D81", 8720), ("ZWEITE", 10320)]),
    ("s01", [("ZWEITE", 14336), ("D41", 14416)]),
])
def test_real_luns_grenze_partitions_on_a_missing_disk(real_set_copy, missing, expected) -> None:
    path = real_set_copy("luns_grenze")
    (path.parent / f"luns_grenze.{missing}").unlink()
    log, sources = analyse(path)
    hints = [e for e in step(log, "Partitionstabelle lesen").entries if e.severity == HINT]
    names = {p.partition_id: p.partition_name for p in sources["table"].partitions}
    assert [(names[e.target.value], e.text.split("übernommen. ")[1]) for e in hints] == [
        (name, f"Sie liegt ab Block {block} auf dem fehlenden Datenträger luns_grenze.{missing}.")
        for name, block in expected]
    errors = [e.text for item in log.steps for e in item.entries if e.severity == ERROR]
    assert len(errors) == 1 and errors[0].endswith(f"aber die Datei luns_grenze.{missing} fehlt.")
    assert_view_hints_in_log(log, sources)


def test_real_klein_has_no_not_stored_area(real_image) -> None:
    log, _ = analyse(real_image("klein").path)
    assert all("nicht gespeichert" not in e.text for e in step(log, "Datenträger anordnen").entries)


# --- severities and coverage of the hints (T021, SC-003) -------------------

def test_every_hint_of_the_views_is_in_the_log(tmp_path: Path) -> None:
    dhd = build_dhd(
        tmp_path / "set.dhd", 64,
        partitions=[system(16), (0x01, "A", 16, 40), (0x01, "B", 40, 40), (0x01, "FAR", 200, 500)],
        raw_slots=[(0x00, 0), (0x01, 64), (0x02, 72), (0x7F, 80), (0x01, 90), (0x05, 100), (0x06, 99), (0xFF, 300)],
    )
    write_lun(dhd, 0, 1, 8 * 512)            # fits its area (64-72)
    write_lun(dhd, 0, 2, 30 * 512)           # file longer than its area (72-99: 27 blocks)
    write_lun(dhd, 0, 3, 3 * 512 + 100)      # not in drive map, not a multiple of 512
    # 0/5 and 0/6 are in the drive map without file
    log, sources = analyse(dhd)

    # Spec 025: the rule itself lives in tests/log_coverage.py and is reused by the mutation tests.
    assert_view_hints_in_log(log, sources)

    # This image must exercise every kind of hint the rule covers.
    layouts = sources["layouts"]
    kinds = {note.kind for layout in layouts for note in layout.notes}
    assert {"file_missing", "not_in_map", "shortened", "not_512_aligned"} <= kinds
    slot_entries = step(log, "Laufwerkstabelle auswerten").entries
    assert any(row.severity == SEVERITY_ERROR for row in build_drive_rows(sources["dev_block"], layouts))
    assert any("ungültige ID/LUN" in entry.text for entry in slot_entries)
    assert any("doppelt" in entry.text for entry in slot_entries)
    assert any("Ende vor Start" in entry.text for entry in slot_entries)
    table = sources["table"]
    assert any(p.extends_beyond_file_end for p in table.partitions)
    assert sources["placements"]  # Spec 028: at least one partition without matching data
    assert overlapping_pairs(table.partitions)


def test_missing_end_marker_and_rejected_system_partition(tmp_path: Path) -> None:
    dhd = build_dhd(tmp_path / "a.dhd", 64, partitions=[system(16), (0xFF, "SYS2", 0, 8)], end_marker=False,
                    config={0x5E8: b"\x01"})
    log, sources = analyse(dhd)
    slots = step(log, "Laufwerkstabelle auswerten").entries
    assert slots[55].severity == ERROR and "keine Endmarke" in slots[55].text
    note_entries = [e for e in step(log, "Datenträger anordnen").entries if "Endmarke" in e.text]
    assert note_entries and note_entries[0].severity == HINT
    rejected = [e for e in step(log, "Partitionstabelle lesen").entries if "verworfen" in e.text]
    assert len(rejected) == 1 and rejected[0].severity == HINT
    reserved = [e for e in step(log, "Konfigurationsblock lesen").entries if "reservierten" in e.text]
    assert reserved[0].severity == HINT and reserved[0].target == LogTarget(TARGET_FIELD, 0x5E8)


# --- failed opening (T025, SC-005) -----------------------------------------

def _failed(manager: ProjectFileManager, path: Path, still_open: Path | None = None) -> AnalysisLog:
    assert manager.open(path) != LockResult.SUCCESS
    return build_failed_open_log(manager.last_attempt, "Meldung", still_open, OPENED_AT)


def test_failed_open_for_wrong_extension_missing_file_and_folder(tmp_path: Path) -> None:
    manager = ProjectFileManager(FakeBackend())
    for path in (tmp_path / "a.txt", tmp_path / "missing.dhd"):
        log = _failed(manager, path)
        assert not log.success
        assert [item.title for item in log.steps] == ["Datei prüfen", "Öffnen abgebrochen"]
        assert log.steps[0].severity == ERROR
        assert log.steps[-1].result == "Meldung" and log.steps[-1].severity == ERROR
    folder = tmp_path / "folder.dhd"
    folder.mkdir()
    log = _failed(manager, folder)
    assert "keine Datei" in log.steps[0].result


def test_failed_open_when_lun_file_is_locked(tmp_path: Path) -> None:
    dhd = build_dhd(tmp_path / "set.dhd", 8)
    write_lun(dhd, 0, 1, 512)
    write_lun(dhd, 0, 2, 512)
    manager = ProjectFileManager(FakeBackend({"set.s02"}))
    log = _failed(manager, dhd, still_open=tmp_path / "other.dhd")

    assert [item.title for item in log.steps] == TITLES[:3] + ["Öffnen abgebrochen"]
    lock = log.steps[2]
    texts = [entry.text for entry in lock.entries]
    assert texts[:2] == ["set.dhd wurde gesperrt.", "set.s01 wurde gesperrt."]
    assert "set.s02 konnte nicht gesperrt werden" in texts[2]
    assert "Die Sperren wurden wieder freigegeben" in texts[3]
    assert lock.severity == ERROR and "set.s02" in lock.result
    assert log.steps[-1].entries[0].text == "Weiterhin wird other.dhd angezeigt."


def test_failed_open_when_lun_file_cannot_be_read(tmp_path: Path) -> None:
    """Spec 012 FR-003 / Spec 017 FR-007: the reason is named, the locks are released."""
    dhd = build_dhd(tmp_path / "set.dhd", 8)
    write_lun(dhd, 0, 1, 512)
    write_lun(dhd, 0, 2, 512)
    manager = ProjectFileManager(FakeBackend(denied={"set.s02"}))
    log = _failed(manager, dhd, still_open=tmp_path / "other.dhd")

    lock = log.steps[2]
    texts = [entry.text for entry in lock.entries]
    assert "set.s02 konnte nicht gesperrt werden" in texts[2]
    assert "es besteht kein Zugriff auf sie" in texts[2]
    assert "Die Sperren wurden wieder freigegeben" in texts[3]
    assert lock.severity == ERROR and "set.s02" in lock.result


# --- plain text (T035, SC-007) ---------------------------------------------

def test_log_to_text(tmp_path: Path) -> None:
    dhd = build_dhd(tmp_path / "a.dhd", 64, partitions=[system(16)], drive_map=[(0, 0, 0)], table_end=64)
    log, _ = analyse(dhd)
    text = log_to_text(log)
    lines = text.splitlines()

    assert lines[0] == "Analyse: a.dhd"
    assert lines[1] == f"Datei: {dhd.resolve()}"
    assert lines[2] == "Geöffnet: 12.12.2026 14:03:27"
    assert lines[3].startswith("Ergebnis: erfolgreich – ")
    assert lines[4] == ""
    body = [line for line in lines[5:] if not line.lstrip().startswith("(")]
    assert len(body) == log.entry_count
    assert body[0].startswith("1  [Info]  Datei prüfen: ")
    assert any(line.startswith("  6.1  [Info]  Slot 0: ") and line.endswith("|  $0500 · Byte $00 · Block 0")
               for line in body)
    explanation = next(line for line in lines[5:] if line.lstrip().startswith("("))
    assert explanation.startswith("    (") or explanation.startswith("      (")
    no_values = next(line for line in body if line.startswith("  1.1 "))
    assert "|" not in no_values


# --- Markdown export -------------------------------------------------------

from cmd_partitionscout.analysis_log import log_to_markdown  # noqa: E402


def test_log_to_markdown_structure(tmp_path: Path) -> None:
    dhd = build_dhd(tmp_path / "a.dhd", 64, partitions=[system(16)], drive_map=[(0, 0, 0)], table_end=64)
    log, _ = analyse(dhd)
    markdown = log_to_markdown(log)
    lines = markdown.splitlines()

    assert lines[0] == "# Analyse: a.dhd"
    assert f"- **Datei:** `{dhd.resolve()}`" in lines
    assert "- **Geöffnet:** 12.12.2026 14:03:27" in lines
    assert "## Übersicht" in lines
    overview = [line for line in lines if re.match(r"\| \d+ \| .* \| \[", line)]
    assert len(overview) == len(log.steps)
    headings = [line for line in lines if line.startswith("## ") and line[3].isdigit()]
    assert headings == [f"## {item.number}. {item.title}" for item in log.steps]
    for item in log.steps:
        assert f'<a id="schritt-{item.number}"></a>' in lines
    entry_rows = [line for line in lines if re.match(r"\| \d+\.\d+ \| ", line)]
    assert len(entry_rows) == sum(len(item.entries) for item in log.steps)
    assert any(row.startswith("| 6.1 | ℹ️ Info | Slot 0: ") and row.endswith("| `$0500 · Byte $00 · Block 0` |")
               for row in entry_rows)
    assert "## Begriffe" in lines
    assert any(line.startswith("- **Slot:** ") for line in lines)


def test_markdown_escapes_table_cells(tmp_path: Path) -> None:
    entry = LogEntry("1.1", HINT, "a | b\nc", "x|y")
    log = AnalysisLog("a.dhd", tmp_path / "a.dhd", OPENED_AT, False,
                      (LogStep(1, "T", "Übersprungen: weil", skipped=True, entries=(entry,)),))
    markdown = log_to_markdown(log)
    assert "| 1.1 | ⚠️ Hinweis | a \\| b c | `x\\|y` |" in markdown
    assert "*Übersprungen: weil*" in markdown
    assert "fehlgeschlagen" in markdown


# --- Spec 026: further signatures (data-model.md, step 4) -------------------

def _two_signatures(path: Path, further: tuple[int, ...] = (128,), blocks: int = 512) -> Path:
    dhd = build_dhd(path, blocks, partitions=[system(16)], drive_map=[(0, 0, 0)], table_end=blocks)
    data = bytearray(dhd.read_bytes())
    for x_blocks in further:
        offset = x_blocks * 512 + 0x5F0
        data[offset:offset + 16] = CMD_HD_SIGNATURE
    dhd.write_bytes(data)
    return dhd


def test_further_signature_is_a_hint_in_the_signature_step(tmp_path: Path) -> None:
    log, sources = analyse(_two_signatures(tmp_path / "zwei.dhd"))
    signature = step(log, "CMD-HD-Signatur suchen")
    texts = [entry.text for entry in signature.entries]

    hit = texts.index("Stelle X = 0: Signatur gefunden. Die CMD-HD beginnt bei Block 0.")
    further = signature.entries[hit + 1]
    assert further.text == "Stelle X = 128: weitere Signatur. HD-DOS benutzt sie nicht, es nimmt die erste ab X = 0."
    assert further.severity == HINT
    assert "Datei $0105F0" in further.values
    assert texts[hit + 2] == ("Stellen X = 128 bis X = 384 (3 Stellen) hinter dem Treffer geprüft – "
                              "außer der genannten keine weitere Signatur.")
    assert signature.severity == HINT
    assert signature.result.endswith("; dahinter 1 weitere Signatur, die HD-DOS nicht benutzt.")
    assert_view_hints_in_log(log, sources)
    disk_notes = [e for e in step(log, "Datenträger anordnen").entries if "Weitere CMD-HD-Signatur" in e.text]
    assert len(disk_notes) == 1 and disk_notes[0].severity == HINT


def test_several_further_signatures_and_plural(tmp_path: Path) -> None:
    log, _ = analyse(_two_signatures(tmp_path / "drei.dhd", further=(128, 384)))
    signature = step(log, "CMD-HD-Signatur suchen")
    hints = [e.text for e in signature.entries if e.severity == HINT]
    assert [t.split(":")[0] for t in hints] == ["Stelle X = 128", "Stelle X = 384"]
    assert signature.result.endswith("; dahinter 2 weitere Signaturen, die HD-DOS nicht benutzt.")
    assert signature.entries[-1].text.endswith("außer den genannten keine weitere Signatur.")


def test_single_position_behind_the_hit_uses_singular(tmp_path: Path) -> None:
    dhd = build_dhd(tmp_path / "klein.dhd", 256, partitions=[system(16)], drive_map=[(0, 0, 0)], table_end=256)
    signature = step(analyse(dhd)[0], "CMD-HD-Signatur suchen")
    assert signature.entries[-1].text == "Stelle X = 128 hinter dem Treffer geprüft – keine weitere Signatur."
    assert signature.severity == INFO
    assert "weitere Signatur, die" not in signature.result


def test_no_position_behind_the_hit_no_summary(tmp_path: Path) -> None:
    dhd = build_dhd(tmp_path / "winzig.dhd", 64, partitions=[system(16)], drive_map=[(0, 0, 0)], table_end=64)
    signature = step(analyse(dhd)[0], "CMD-HD-Signatur suchen")
    assert "Signatur gefunden" in signature.entries[-1].text


def test_glossary_explains_further_signature(tmp_path: Path) -> None:
    assert "weitere Signatur" in GLOSSARY
    log, _ = analyse(_two_signatures(tmp_path / "zwei.dhd"))
    explained = [text.split(":")[0] for item in all_items(log) for text in item.explanations]
    assert "weitere Signatur" in explained


# --- Spec 027: drive removed with "add drive" --------------------------------------

def test_real_luns_entfernt_logs_the_removed_drive(real_image) -> None:
    # Spec 027, research R3: the drive map has 0/0 and 0/1; .s10 is still next to the DHD file.
    log, sources = analyse(real_image("luns_entfernt").path)
    assert step(log, "Laufwerkstabelle auswerten").result == "2 Laufwerke übernommen; Tabellenende bei Block 12288."
    drive_map = step(log, "Laufwerkstabelle auswerten").entries
    assert drive_map[1].text == "Slot 1: ID 0 / LUN 1, Start bei Block 8192 – übernommen."
    disks = step(log, "Datenträger anordnen")
    assert disks.result == "3 Datenträger wurden im gemeinsamen Blockbereich der CMD-HD angeordnet."
    assert "luns_entfernt.s10, ID 1 / LUN 0): Start bei Block 12288" in disks.entries[2].text
    assert "steht nicht in der Laufwerkstabelle" in disks.entries[2].text
    hints = [e.text for item in log.steps for e in item.entries if e.severity == HINT]
    # Spec 028 US3: ZWEITE and D41 lie (partly) on .s10, which HD-DOS cannot reach.
    assert hints == [
        "Partition 3 „ZWEITE“, Typ Native, Start bei Block 10320, 4096 Blöcke (2 MB) – übernommen. "
        "Sie liegt ab Block 12288 auf luns_entfernt.s10, der nicht in der Laufwerkstabelle steht; "
        "HD-DOS erreicht diesen Teil nicht.",
        "Partition 4 „D41“, Typ 1541, Start bei Block 14416, 342 Blöcke (171 KB) – übernommen. "
        "Sie liegt ab Block 14416 auf luns_entfernt.s10, der nicht in der Laufwerkstabelle steht; "
        "HD-DOS erreicht diesen Teil nicht.",
        "Datenträger 2: ID 1 / LUN 0 steht nicht in der Laufwerkstabelle der DHD-Datei; "
        "der Datenträger wurde lückenlos hinter den übrigen angeordnet.",
    ]
    table_hints = [e for e in step(log, "Partitionstabelle lesen").entries if e.severity == HINT]
    ids = {p.partition_name: p.partition_id for p in sources["table"].partitions}
    assert [e.target for e in table_hints] == [LogTarget(TARGET_PARTITION, ids["ZWEITE"]),
                                               LogTarget(TARGET_PARTITION, ids["D41"])]
    assert any(line.startswith("nicht erreichbar:") for e in table_hints for line in e.explanations)
    assert not any(e.severity == ERROR for item in log.steps for e in item.entries)
    assert_view_hints_in_log(log, sources)


def test_real_luns_entfernt_without_the_removed_file(real_set_copy) -> None:
    # Spec 027, research R3: without .s10, partitions 3 and 4 reach past the end of the files;
    # Spec 028: the end of the drive map is known, so the hint names it.
    path = real_set_copy("luns_entfernt")
    (path.parent / "luns_entfernt.s10").unlink()
    log, sources = analyse(path)
    assert step(log, "Datenträger anordnen").result == \
        "2 Datenträger wurden im gemeinsamen Blockbereich der CMD-HD angeordnet."
    hints = [e.text for item in log.steps for e in item.entries if e.severity == HINT]
    assert [text.split(" „")[0] for text in hints] == ["Partition 3", "Partition 4"]
    assert [text.split("übernommen. ")[1] for text in hints] == [
        "Sie reicht über das Ende der Laufwerkstabelle hinaus (ab Block 12288); HD-DOS erreicht diesen Teil nicht.",
        "Sie reicht über das Ende der Laufwerkstabelle hinaus (ab Block 14416); HD-DOS erreicht diesen Teil nicht.",
    ]
    assert not any(e.severity == ERROR for item in log.steps for e in item.entries)
    assert_view_hints_in_log(log, sources)


# --- Spec 029: remnants of deleted partitions ------------------------------

from cmd_partitionscout.analysis_log import TARGET_DELETED  # noqa: E402

TABLE_STEP = "Partitionstabelle lesen"
RESULT_STEP = TITLES[9]


def _remnant_entries(log: AnalysisLog) -> list[LogEntry]:
    return [entry for entry in step(log, TABLE_STEP).entries if "Rest einer gelöschten Partition" in entry.text]


def test_log_lists_each_remnant_with_jump_target(real_image) -> None:
    """T013, FR-005: info entry per remnant with values and jump target."""
    log, sources = analyse(real_image("geloescht").path)
    remnants = _remnant_entries(log)
    assert [entry.target for entry in remnants] == [LogTarget(TARGET_DELETED, 3), LogTarget(TARGET_DELETED, 5)]
    assert all(entry.severity == INFO for entry in remnants)
    first = sources["table"].deleted[0]
    assert remnants[0].text == ("Eintrag 3 „DRITTE“: Rest einer gelöschten Partition (Typ-Byte $00), früher Start "
                                "bei Block 870, 1600 Blöcke (800 KB) – wird in der Partitionstabelle als gelöscht gezeigt.")
    assert f"Datei ${first.byte_offset:06X}" in remnants[0].values and "Byte $00" in remnants[0].values
    assert step(log, TABLE_STEP).result == "5 Partitionen gefunden, dazu 2 Reste gelöschter Partitionen."
    assert "Reiter „Partitionen“: 5 Partitionen und 2 Reste gelöschter Partitionen in der Tabelle." in [
        entry.text for entry in step(log, RESULT_STEP).entries]


def test_log_lists_remnants_of_following_sectors(real_image) -> None:
    """T013: remnants in following sectors with their number; one remnant in the singular."""
    log, _ = analyse(real_image("folgesektoren").path)
    assert [entry.target.value for entry in _remnant_entries(log)] == [10, 17, 18, 20]

    log, _ = analyse(real_image("luns_loeschen").path)
    assert [entry.target.value for entry in _remnant_entries(log)] == [1]
    assert step(log, TABLE_STEP).result.endswith(", dazu 1 Rest einer gelöschten Partition.")


def test_log_without_remnants_is_unchanged(real_image) -> None:
    """T013: without remnants no entry, result sentences as before."""
    log, _ = analyse(real_image("alle_typen").path)
    assert _remnant_entries(log) == []
    assert step(log, TABLE_STEP).result.endswith("Partitionen gefunden.")
    assert any(entry.text.startswith("Reiter „Partitionen“: ") and entry.text.endswith("Partitionen in der Tabelle.")
               and "Reste" not in entry.text for entry in step(log, RESULT_STEP).entries)


def test_remnant_without_name_and_glossary(real_image, tmp_path: Path) -> None:
    """T013: remnant without a name; glossary „gelöschte Partition“ at the first remnant."""
    source = real_image("geloescht").path
    data = bytearray(source.read_bytes())
    remnant_offset = read_partition_table(
        source, find_cmd_hd_signature(source).x_blocks * BLOCK_SIZE).deleted[0].byte_offset
    data[remnant_offset + 5:remnant_offset + 21] = b"\xa0" * 16  # Delete the name of remnant 3
    dhd = tmp_path / "ohne_namen.dhd"
    dhd.write_bytes(bytes(data))

    log, _ = analyse(dhd)
    remnant = next(entry for entry in step(log, TABLE_STEP).entries if entry.target == LogTarget(TARGET_DELETED, 3))
    assert remnant.text.startswith("Eintrag 3 ohne Namen: Rest einer gelöschten Partition (Typ-Byte $00)")
    explained = [text.split(":")[0] for item in all_items(log) for text in item.explanations]
    assert explained.count("gelöschte Partition") == 1
    # Explained at the first occurrence: in the result of the step or at the first remnant.
    table_step = step(log, TABLE_STEP)
    assert any(t.startswith("gelöschte Partition:") for t in table_step.explanations + remnant.explanations)
    assert "gelöschte Partition" in GLOSSARY


def test_remnant_before_an_invalid_link_is_named_but_not_shown(real_image, tmp_path: Path) -> None:
    """T013, spec edge case: faulty table → remnant recognized, not shown, without jump target."""
    source = real_image("geloescht").path
    broken = tmp_path / "geloescht_kaputt.dhd"
    data = bytearray(source.read_bytes())
    location = read_partition_table(source, find_cmd_hd_signature(source).x_blocks * BLOCK_SIZE).location
    data[location.table_byte_offset:location.table_byte_offset + 2] = b"\x01\x00"
    broken.write_bytes(bytes(data))

    log, sources = analyse(broken)
    assert sources["table"].status == "invalid_chain"
    remnants = _remnant_entries(log)
    assert len(remnants) == 2
    assert all(entry.text.endswith("– erkannt, wird wegen des Fehlers nicht angezeigt.") for entry in remnants)
    assert all(entry.target is None for entry in remnants)
    assert sources["table"].deleted == ()


def test_sector_entries_add_up_to_eight(real_image) -> None:
    """T013, contracts „Invariante“: empty + remnants + others = 8 per sector (sector 0 of geloescht)."""
    log, sources = analyse(real_image("geloescht").path)
    entries = step(log, TABLE_STEP).entries
    shown = len([p for p in sources["table"].partitions if p.partition_number < 8])
    remnants = len([d for d in sources["table"].deleted if d.partition_number < 8])
    assert (shown, remnants) == (5, 2)
    assert "1 leerer Eintrag in Sektor 0 übersprungen." in [entry.text for entry in entries]


# --- Spec 029, US4: partitions with 0 blocks ------------------------------

ZERO_SENTENCE = "Sie ist laut Partitionstabelle 0 Blöcke groß."


def _with_entry_size_zero(source: Path, target: Path, number: int, deleted: bool = False) -> Path:
    table = read_partition_table(source, find_cmd_hd_signature(source).x_blocks * BLOCK_SIZE)
    if deleted:
        offset = next(d.byte_offset for d in table.deleted if d.partition_number == number)
    else:
        location = table.location
        offset = location.table_byte_offset + (number // 8) * 256 + (number % 8) * 32
    data = bytearray(source.read_bytes())
    data[offset + 30:offset + 32] = b"\x00\x00"
    target.write_bytes(bytes(data))
    return target


def test_partition_of_size_zero_gets_a_hint(real_image, tmp_path: Path) -> None:
    """T029, FR-007: still taken over, hint with jump target."""
    dhd = _with_entry_size_zero(real_image("alle_typen").path, tmp_path / "null.dhd", 4)
    log, sources = analyse(dhd)
    partition = next(p for p in sources["table"].partitions if p.partition_number == 4)
    assert len(sources["table"].partitions) == 8
    hinted = [e for e in step(log, TABLE_STEP).entries if ZERO_SENTENCE in e.text]
    assert len(hinted) == 1
    assert hinted[0].severity == HINT
    assert hinted[0].target == LogTarget(TARGET_PARTITION, partition.partition_id)
    assert hinted[0].text.endswith(f"– übernommen. {ZERO_SENTENCE}")
    assert_view_hints_in_log(log, sources)


def test_remnant_of_size_zero_and_real_images_have_no_zero_hint(real_image, tmp_path: Path) -> None:
    """T029: a remnant with size 0 is no case for the hint; real images without a hint."""
    dhd = _with_entry_size_zero(real_image("geloescht").path, tmp_path / "rest_null.dhd", 3, deleted=True)
    log, sources = analyse(dhd)
    assert [d.size_scsi_blocks for d in sources["table"].deleted if d.partition_number == 3] == [0]
    assert not any(ZERO_SENTENCE in e.text for e in step(log, TABLE_STEP).entries)
    for name in ("alle_typen", "folgesektoren", "luns_grenze"):
        log, _ = analyse(real_image(name).path)
        assert not any(ZERO_SENTENCE in e.text for e in step(log, TABLE_STEP).entries)


# --- Spec 031 (research R10): every part of the coverage rule fires --------
#
# The rule in tests/log_coverage.py is split into parts. Each test below
# falsifies the log of an image in one place and expects the rule to fail,
# so that no part can get lost while splitting.

import dataclasses  # noqa: E402


def _falsified(log: AnalysisLog, change) -> AnalysisLog:
    """The log with ``change(entry)`` applied to every entry; ``None`` removes the entry."""
    steps = []
    for item in log.steps:
        entries = tuple(new for new in (change(entry) for entry in item.entries) if new is not None)
        steps.append(dataclasses.replace(item, entries=entries))
    return dataclasses.replace(log, steps=tuple(steps))


def _all_hints_image(tmp_path: Path) -> Path:
    """The image of ``test_every_hint_of_the_views_is_in_the_log``."""
    dhd = build_dhd(
        tmp_path / "set.dhd", 64,
        partitions=[system(16), (0x01, "A", 16, 40), (0x01, "B", 40, 40), (0x01, "FAR", 200, 500)],
        raw_slots=[(0x00, 0), (0x01, 64), (0x02, 72), (0x7F, 80), (0x01, 90), (0x05, 100), (0x06, 99), (0xFF, 300)],
    )
    write_lun(dhd, 0, 1, 8 * 512)
    write_lun(dhd, 0, 2, 30 * 512)
    write_lun(dhd, 0, 3, 3 * 512 + 100)
    return dhd


def _rule_fails(log: AnalysisLog, sources, change, message: str | None = None) -> None:
    assert_view_hints_in_log(log, sources)
    with pytest.raises(AssertionError, match=message):
        assert_view_hints_in_log(_falsified(log, change), sources)


def test_coverage_rule_notices_a_missing_disk_note(tmp_path: Path) -> None:
    log, sources = analyse(_all_hints_image(tmp_path))
    _rule_fails(log, sources, lambda e: None if e.text.startswith("Datenträger 3: ") else e,
                "Hinweis der Grafik fehlt im Log")


def test_coverage_rule_notices_a_disk_note_with_wrong_severity(tmp_path: Path) -> None:
    log, sources = analyse(_all_hints_image(tmp_path))
    _rule_fails(log, sources, lambda e: dataclasses.replace(e, severity=INFO)
                if e.text.startswith("Datenträger 3: ") and e.severity == HINT else e)


def test_coverage_rule_notices_a_missing_unstored_area(real_image) -> None:
    log, sources = analyse(real_image("hinter_dateiende").path)
    _rule_fails(log, sources, lambda e: dataclasses.replace(e, text=e.text.replace("nicht gespeichert", "–"))
                if "nicht gespeichert" in e.text else e, "Grafik zeigt nicht gespeicherten Bereich")


def test_coverage_rule_notices_a_drive_map_row_without_error(tmp_path: Path) -> None:
    log, sources = analyse(_all_hints_image(tmp_path))
    slots = step(log, "Laufwerkstabelle auswerten")
    errors = {e.number for e in slots.entries if e.severity == ERROR}
    assert errors
    _rule_fails(log, sources, lambda e: dataclasses.replace(e, severity=INFO) if e.number in errors else e)


def test_coverage_rule_notices_a_partition_without_its_placement_hint(real_image) -> None:
    log, sources = analyse(real_image("hinter_dateiende").path)
    table = step(log, TABLE_STEP)
    hinted = {e.number for e in table.entries if e.severity == HINT and e.target is not None}
    assert hinted
    _rule_fails(log, sources, lambda e: dataclasses.replace(e, severity=INFO) if e.number in hinted else e,
                "liegt ohne passende Daten")


def test_coverage_rule_notices_a_placement_hint_without_reason(real_image) -> None:
    log, sources = analyse(real_image("klein").path)
    entry = next(e for e in step(log, TABLE_STEP).entries
                 if e.target is not None and e.target.kind == TARGET_PARTITION)
    _rule_fails(log, sources, lambda e: dataclasses.replace(e, severity=HINT, text=e.text + " reicht über")
                if e is entry else e, "Lagehinweis ohne Grund")


def test_coverage_rule_notices_a_missing_zero_size_hint(real_image, tmp_path: Path) -> None:
    log, sources = analyse(_with_entry_size_zero(real_image("alle_typen").path, tmp_path / "null.dhd", 4))
    _rule_fails(log, sources, lambda e: dataclasses.replace(e, text=e.text.replace(ZERO_SENTENCE, ""))
                if ZERO_SENTENCE in e.text else e, "hat 0 Blöcke")


def test_coverage_rule_notices_a_zero_size_hint_on_a_normal_partition(real_image) -> None:
    log, sources = analyse(real_image("klein").path)
    entry = next(e for e in step(log, TABLE_STEP).entries
                 if e.target is not None and e.target.kind == TARGET_PARTITION)
    _rule_fails(log, sources, lambda e: dataclasses.replace(e, text=e.text + " " + ZERO_SENTENCE)
                if e is entry else e, "ist nicht 0 Blöcke groß")


def test_coverage_rule_notices_a_missing_remnant(real_image) -> None:
    log, sources = analyse(real_image("geloescht").path)
    _rule_fails(log, sources, lambda e: None if e.target is not None and e.target.kind == TARGET_DELETED else e,
                "steht in der Tabelle")


def test_coverage_rule_notices_a_remnant_that_is_not_shown(real_image) -> None:
    log, sources = analyse(real_image("geloescht").path)
    untargeted = next(e for e in step(log, TABLE_STEP).entries if e.target is None)
    _rule_fails(log, sources, lambda e: dataclasses.replace(e, target=LogTarget(TARGET_DELETED, 99))
                if e is untargeted else e, "Log verweist auf nicht gezeigte Reste")


def test_coverage_rule_notices_a_missing_overlap(tmp_path: Path) -> None:
    log, sources = analyse(_all_hints_image(tmp_path))
    _rule_fails(log, sources, lambda e: None if "überschneiden sich" in e.text else e, "Überlappung fehlt im Log")


# --- Spec 031: contract of the package (contracts/analysis-log-package.md) --

PUBLIC_NAMES = (
    "INFO", "HINT", "ERROR", "SEVERITY_TEXTS",
    "TARGET_SLOT", "TARGET_FIELD", "TARGET_PARTITION", "TARGET_DISK", "TARGET_DELETED",
    "LogTarget", "LogEntry", "LogStep", "AnalysisLog", "GLOSSARY",
    "build_open_log", "build_failed_open_log", "log_to_text", "log_to_markdown",
    "max_severity", "SEVERITY_MARKS", "TIME_FORMAT", "SIGNATURE_SEARCH_LIMIT", "MAX_SCSI_ID", "MAX_LUN",
)


def test_public_names_stay_importable_from_the_package() -> None:
    import cmd_partitionscout.analysis_log as package

    assert sorted(package.__all__) == sorted(PUBLIC_NAMES)
    for name in PUBLIC_NAMES:
        assert hasattr(package, name), name


def test_no_module_of_the_package_imports_qt() -> None:
    folder = Path(__file__).resolve().parent.parent / "src" / "cmd_partitionscout" / "analysis_log"
    modules = sorted(folder.glob("*.py"))
    assert len(modules) == 10
    for module in modules:
        assert "PySide6" not in module.read_text(encoding="utf-8"), module.name
