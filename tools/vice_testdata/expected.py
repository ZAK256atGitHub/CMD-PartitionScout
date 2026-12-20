"""Expected values from the emulated C64 (Spec 021, research R5, R6; contracts/files.md).

``parse_basic_listing`` splits the partition list loaded with ``LOAD"$=P",8``
as it stands as a BASIC program in the C64 memory: line number = partition
number, then the name in quotes and the type text. The header line starts
with RVS-ON ($12). Runs with Python 3.10.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any
from collections.abc import Sequence

FORMAT = 1
RVS_ON = 0x12
SOURCE = 'LOAD"$=P",8 (Speicher ab $0801) und Status über Kanal 15'
# Spec 026 (research D7): after an aborted reinstallation the HD does not respond.
NO_RESPONSE = "keine Antwort"

# Type text from $=P -> type name of the application (partition_table.PARTITION_TYPES).
# Confirmed with the scenario alle_typen (HD-DOS 1.92, HD-Tools 1.12; research R6).
TYPE_TEXTS = {
    "SYS": "Systempartition",
    "NAT": "Native",
    "41": "1541",
    "71": "1571",
    "81": "1581",
    "C81": "1581CPM",
    "PRN": "Print Queue",
    "FOR": "Foreign",
}


class ExpectedError(Exception):
    pass


@dataclass(frozen=True)
class C64Partition:
    number: int
    name: str
    type_text: str


def _petscii_text(raw: bytes) -> str:
    return "".join(chr(b) if 0x20 <= b < 0x7F else "?" for b in raw)


def parse_basic_listing(ram: bytes, start: int = 0x0801) -> tuple[C64Partition, ...]:
    """Split the loaded directory list (without the header line)."""
    partitions: list[C64Partition] = []
    offset = 0
    while offset + 4 <= len(ram):
        link = ram[offset] | ram[offset + 1] << 8
        if link == 0:
            break
        number = ram[offset + 2] | ram[offset + 3] << 8
        end = ram.index(0, offset + 4)
        content = ram[offset + 4:end]
        next_offset = link - start
        if next_offset <= offset:
            raise ExpectedError(f"Verkettung der Liste kaputt bei ${start + offset:04X}")
        offset = next_offset
        if content[:1] == bytes([RVS_ON]):
            continue  # Header line "CMD HD"
        first = content.find(b'"')
        second = content.find(b'"', first + 1)
        if first < 0 or second < 0:
            continue  # Line without a name (e.g. the closing line)
        name = _petscii_text(content[first + 1:second])
        type_text = _petscii_text(content[second + 1:]).strip()
        partitions.append(C64Partition(number, name, type_text))
    return tuple(partitions)


def app_type(type_text: str) -> str:
    """Type name of the application for a type text from ``$=P``."""
    try:
        return TYPE_TEXTS[type_text]
    except KeyError:
        raise ExpectedError(f"Unbekannter Typtext {type_text!r} in $=P; TYPE_TEXTS ergänzen") from None


def missing_or_extra(scenario: Any, partitions: Sequence[C64Partition], app_numbers: Sequence[int]) -> list[str]:
    """Partitions that are missing or extra according to ``$=P`` or the image.

    Unlike a shortened name (only a warning) this means: the scenario was
    not carried out, and the image must not be stored.
    """
    wanted = {p.number for p in scenario.partitions} | {0}
    problems: list[str] = []
    for source, numbers in (("$=P", {p.number for p in partitions}), ("dem Abbild", set(app_numbers))):
        if numbers - wanted:
            problems.append(f"in {source} zusätzlich: {sorted(numbers - wanted)}")
        if wanted - numbers:
            problems.append(f"in {source} fehlen: {sorted(wanted - numbers)}")
    return problems


def _without_none(*pairs: tuple[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in pairs if value is not None}


def expected_drive_order(scenario: Any) -> tuple[tuple[int, int], ...]:
    """Drive map according to the scenario: ID 0/LUN 0, then all with ``in_table`` in file order.

    Removed drives (``[[remove_drive]]``, Spec 027) are missing; the following ones move up.
    """
    removed = {(r.scsi_id, r.lun) for r in getattr(scenario, "removed_drives", ())}
    return ((0, 0),) + tuple((d.scsi_id, d.lun) for d in getattr(scenario, "drives", ())
                             if d.in_table and (d.scsi_id, d.lun) not in removed)


def _drive_list(drives: Sequence[Sequence[int]]) -> str:
    return ", ".join(f"{scsi_id}/{lun}" for scsi_id, lun in drives)


def drive_order_deviation(scenario: Any, drive_table: Sequence[tuple[int, int]] | None) -> str | None:
    """Deviation of the table shown by „add drive“ from the scenario (Spec 024, research R5)."""
    wanted = expected_drive_order(scenario)
    if drive_table is None:
        return "Laufwerkstabelle von „add drive“ nicht gelesen"
    shown = tuple(tuple(item) for item in drive_table)
    if shown != wanted:
        return f"Laufwerkstabelle: ID/LUN {_drive_list(shown)} statt {_drive_list(wanted)} laut Szenario"
    return None


def build_expected(
    scenario: Any,
    drive_status: str,
    partitions: Sequence[C64Partition],
    drive_table: Sequence[tuple[int, int]] | None = None,
) -> dict[str, Any]:
    """Content of ``<scenario>.expected.json`` (contracts/files.md).

    ``drive_table`` is the drive map as „add drive“ shows it after the last
    pass (Spec 024); only for scenarios with drives.
    """
    deviations: list[str] = []
    by_number = {p.number: p for p in partitions}
    for requested in scenario.partitions:
        found = by_number.get(requested.number)
        if found is None:
            deviations.append(f"Partition {requested.number} fehlt in $=P")
        elif found.name != requested.name:
            deviations.append(f"Partition {requested.number}: Name {found.name!r} statt {requested.name!r}")
    requested_numbers = {p.number for p in scenario.partitions} | {0}
    for found in partitions:
        if found.number not in requested_numbers:
            deviations.append(f"Partition {found.number} {found.name!r} steht in $=P, aber nicht im Szenario")
    for found in partitions:
        app_type(found.type_text)
    scenario_values: dict[str, Any] = {
        "partitions": [_without_none(("number", p.number), ("name", p.name), ("type", p.type), ("blocks", p.blocks))
                       for p in scenario.partitions],
        "expected_hints": list(scenario.expected_hints),
    }
    if getattr(scenario, "uses_steps", False):
        # Only for scenarios with [[step]], so that earlier expected values stay byte-identical (Spec 022, R5).
        scenario_values["steps"] = [
            _without_none(("action", s.action), ("number", s.number), ("name", s.name), ("type", s.type),
                          ("blocks", s.blocks))
            for s in scenario.steps
        ]
        scenario_values["deleted"] = [{"number": d.number, "name": d.name} for d in scenario.deleted]
        if getattr(scenario, "delete_fails", False):
            # Only if set, so that earlier expected values stay byte-identical (Spec 024, R8).
            scenario_values["delete_fails"] = True
    if getattr(scenario, "start_block", None) is not None:
        # Only with a set start block, so that earlier expected values stay byte-identical (Spec 023, R4).
        scenario_values["start_block"] = scenario.start_block
    installs = getattr(scenario, "installs", ())
    if installs:
        # Only for scenarios with installations, so that earlier expected values stay byte-identical (Spec 026).
        scenario_values["install_mode"] = scenario.install_mode
        scenario_values["installs"] = [
            {"start_block": item.start_block,
             **({"clear_below": False} if not item.clear_below else {}),
             **({"expect_error": item.expect_error} if item.expect_error else {})}
            for item in installs
        ]
    c64: dict[str, Any] = {
        "source": SOURCE,
        "drive_status": drive_status,
        "partitions": [
            {"number": p.number, "name": p.name, "type_text": p.type_text} for p in partitions
        ],
    }
    drives = getattr(scenario, "drives", ())
    if drives:
        # Only for scenarios with drives, so that earlier expected values stay byte-identical (Spec 024, R5).
        c64["drives"] = [[scsi_id, lun] for scsi_id, lun in (drive_table or ())]
        scenario_values["drives"] = [
            {"id": d.scsi_id, "lun": d.lun, "size_bytes": d.size_bytes, "in_table": d.in_table} for d in drives
        ]
        if getattr(scenario, "drives_before_steps", None) is not None:
            scenario_values["drives_before_steps"] = scenario.drives_before_steps
        removed_drives = getattr(scenario, "removed_drives", ())
        if removed_drives:
            # Only with [[remove_drive]], so that earlier expected values stay byte-identical (Spec 027, D4).
            scenario_values["removed_drives"] = [{"id": r.scsi_id, "lun": r.lun} for r in removed_drives]
        deviation = drive_order_deviation(scenario, drive_table)
        if deviation:
            deviations.append(deviation)
    return {
        "format": FORMAT,
        "scenario": scenario.name,
        "c64": c64,
        "scenario_values": scenario_values,
        "deviations": deviations,
    }
