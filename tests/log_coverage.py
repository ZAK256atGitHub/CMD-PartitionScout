"""Coverage rule of the analysis log (Spec 017 SC-003, Spec 025 FR-008, research R6).

Every hint the views show is also in the analysis log, with the severity
the view uses. Used by the coverage test in ``tests/test_analysis_log.py``
and by the mutation tests (``tests/test_mutations.py``).
"""

from __future__ import annotations

from cmd_partitionscout.analysis_log import ERROR, HINT, INFO, TARGET_DELETED, TARGET_PARTITION, LogTarget
from cmd_partitionscout.dev_block import SEVERITY_ERROR, build_drive_rows
from cmd_partitionscout.disk_set import build_disk_segments, partition_placements
from cmd_partitionscout.partition_table import overlapping_pairs


def _step(log, title: str):
    return next(item for item in log.steps if item.title == title)


def assert_view_hints_in_log(log, sources) -> None:
    """Check the coverage rule for an evaluated image; ``sources`` as from ``analyse()``.

    Spec 031 (research R10): one function per part of the rule, in this order.
    """
    texts = {entry.text: entry for item in log.steps for entry in item.entries}
    _assert_disk_notes(texts, sources["layouts"])
    _assert_unstored_areas(texts, sources["layouts"], sources["parts"])
    _assert_drive_map_rows(log, sources["dev_block"], sources["layouts"])
    table = sources["table"]
    if table is not None and table.status == "success":
        table_entries = _step(log, "Partitionstabelle lesen").entries
        _assert_placement_hints(table_entries, table, sources)
        _assert_zero_size_hints(table_entries, table)
        _assert_remnants(log, table_entries, table)
        _assert_overlaps(table_entries, table)


def _assert_disk_notes(texts, layouts) -> None:
    """Notes of the disks (DiskNote) in the graphic."""
    for index, layout in enumerate(layouts):
        for note in layout.notes:
            text = f"Datenträger {index}: {note.detail}"
            assert text in texts, f"Hinweis der Grafik fehlt im Log: {text}"
            expected = ERROR if note.kind == "file_missing" else HINT if note.warning else INFO
            assert texts[text].severity == expected, (text, texts[text].severity, expected)


def _assert_unstored_areas(texts, layouts, parts_by_disk) -> None:
    """Areas of the graphic that are not stored (Spec 025, finding B1a), same segments as MainWindow."""
    for index, layout in enumerate(layouts):
        segments = build_disk_segments(layout, index, parts_by_disk.get(index, ()))
        shown = any(s.is_unstored or s.unstored_from_blocks is not None for s in segments)
        entry = next(e for e in texts.values() if e.text.startswith(f"Datenträger {index} ("))
        assert ("nicht gespeichert" in entry.text) == shown, (
            f"Datenträger {index}: Grafik zeigt nicht gespeicherten Bereich = {shown}, Log: {entry.text}"
        )
        if shown:
            assert entry.severity == INFO, entry.severity


def _assert_drive_map_rows(log, dev_block, layouts) -> None:
    """Rows of the drive map in the „DevBlock“ tab."""
    if dev_block is None:
        return
    slot_entries = _step(log, "Laufwerkstabelle auswerten").entries
    for row in build_drive_rows(dev_block, layouts):
        if row.severity == SEVERITY_ERROR and row.slot is not None and row.status_text != "Datei fehlt":
            assert slot_entries[row.slot.slot].severity == ERROR, (row.slot.slot, row.status_text)


def _assert_placement_hints(table_entries, table, sources) -> None:
    """Partitions without matching data (Spec 028, research R8)."""
    layouts = sources["layouts"]
    parts_by_disk = sources["parts"]
    placements = sources.get("placements")
    if placements is None:
        placements = partition_placements(layouts, parts_by_disk)
    marked = set()
    for index, layout in enumerate(layouts):
        for segment in build_disk_segments(layout, index, parts_by_disk.get(index, ())):
            if segment.partition is not None and segment.truncated:
                marked.add(segment.partition.partition_id)
    # Graphic → log: every outlined partition has reasons. Not necessarily the other way round,
    # because the graphic cuts overlapping parts back to their predecessor (Spec 028, research R3).
    assert marked <= set(placements), (
        f"Umrandete Partitionen ohne Grund: {sorted(marked - set(placements))}"
    )
    for partition in table.partitions:
        target = LogTarget(TARGET_PARTITION, partition.partition_id)
        reasons = placements.get(partition.partition_id, ())
        matching = [e for e in table_entries
                    if e.target == target and any(r.text in e.text for r in reasons)]
        if reasons:
            assert len(matching) == 1 and matching[0].severity == HINT, (
                f"Partition {partition.partition_number} liegt ohne passende Daten, Log: {matching}"
            )
            assert all(r.text in matching[0].text for r in reasons), matching[0].text
        else:
            hinted = [e for e in table_entries if e.target == target and e.severity == HINT
                      and ("reicht über" in e.text or "liegt ab Block" in e.text)]
            assert not hinted, f"Partition {partition.partition_number} hat einen Lagehinweis ohne Grund: {hinted}"


def _assert_zero_size_hints(table_entries, table) -> None:
    """Partitions with 0 blocks (Spec 029, research R8 point 2): exactly one hint."""
    for partition in table.partitions:
        target = LogTarget(TARGET_PARTITION, partition.partition_id)
        zero = [e for e in table_entries if e.target == target and "0 Blöcke groß" in e.text]
        if partition.size_scsi_blocks == 0:
            assert len(zero) == 1 and zero[0].severity == HINT, (
                f"Partition {partition.partition_number} hat 0 Blöcke, Log: {zero}"
            )
        else:
            assert not zero, f"Partition {partition.partition_number} ist nicht 0 Blöcke groß: {zero}"


def _assert_remnants(log, table_entries, table) -> None:
    """Remnants of deleted partitions (Spec 029, research R8): table row ↔ exactly one log entry."""
    numbers = {entry.partition_number for entry in table.deleted}
    for number in numbers:
        matching = [e for e in table_entries if e.target == LogTarget(TARGET_DELETED, number)]
        assert len(matching) == 1 and matching[0].severity == INFO, (
            f"Rest {number} steht in der Tabelle, Log: {matching}"
        )
    stray = [e for item in log.steps for e in item.entries
             if e.target is not None and e.target.kind == TARGET_DELETED and e.target.value not in numbers]
    assert not stray, f"Log verweist auf nicht gezeigte Reste: {stray}"


def _assert_overlaps(table_entries, table) -> None:
    """Overlapping partitions: exactly one entry per pair."""
    for first, second in overlapping_pairs(table.partitions):
        label = f"Partition {first.partition_number} und Partition {second.partition_number}"
        assert sum(label in e.text for e in table_entries) == 1, f"Überlappung fehlt im Log: {label}"
