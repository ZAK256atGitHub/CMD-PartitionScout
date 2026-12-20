"""Scenarios as TOML files in ``scenarios/`` (Spec 021, contracts/files.md).

A scenario describes either only partitions to create (``[[partition]]``)
or a sequence of steps (``[[step]]``) with creating and deleting (Spec 022).
When loading, the steps are played on the used numbers; this gives the
final state (``partitions``) and the remnants (``deleted``).

Optionally ``start_block`` sets the block at which ``create sys`` creates
the system (Spec 023, research R1); without it the default 384 applies.

``[[drive]]`` describes further SCSI drives as LUN files next to the DHD
file (Spec 024). The generator adds those with ``in_table`` to the drive map
with „add drive“, in the order of the file. ``drives_before_steps = n``
adds only the first n drives before the partition steps and the rest
afterwards: HD-Tools 1.12 cannot create a partition with a full drive map
(research.md, addendum R4). ``delete_fails = true`` records the delete bug
across drive boundaries: the delete steps at the end do not change the
partition table (research.md R8).

``[[install]]`` with ``install_mode`` describes two installations of HD-DOS,
each with a start block and its own partitions (Spec 026, research D1):
``compose`` builds each on its own disk and composes the image,
``reinstall`` runs ``create sys`` a second time in installation mode, with
``clear_below`` and optionally ``expect_error``.

``[[remove_drive]]`` removes drives again with „add drive“ after all
partition steps (answer R, Spec 027, research D2). The following drives move
up in the drive map, the partition table stays unchanged; the file of the
removed drive stays next to the DHD file.

``scenario_from_dict`` checks without ``tomllib``; only ``load_scenario``
needs Python ≥ 3.11.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, TypeGuard
from collections.abc import Mapping, Sequence

SCENARIO_DIR = Path(__file__).resolve().parent / "scenarios"
NAME_PATTERN = re.compile(r"^[a-z0-9_]+$")
PARTITION_NAME_PATTERN = re.compile(r"^[A-Z0-9 ._-]{1,16}$")
TYPES = ("native", "1541", "1571", "1581", "1581cpm", "printbuffer", "foreign")
NATIVE_STEP = 256
_SIZE_UNITS = {"": 1, "B": 1, "KIB": 1024, "MIB": 1024 * 1024}
# create sys sets the start block in steps of 128 (0–255 steps) and
# needs at least 2048 free blocks behind it (Spec 023, research R1).
DEFAULT_START_BLOCK = 384
START_BLOCK_STEP = 128
MAX_START_BLOCK = 255 * START_BLOCK_STEP
BLOCKS_AFTER_START = 2048
# The drive map has 56 slots; the last used one is the end marker, the
# first is ID 0/LUN 0 (the DHD file). „add drive“ v2.00 adds at most 55
# drives (Spec 024, research R1).
MAX_TABLE_DRIVES = 55
MAX_SCSI_ID = 6
MAX_LUN = 7


class ScenarioError(Exception):
    def __init__(self, source: str, field: str, reason: str) -> None:
        super().__init__(f"{source}: {field}: {reason}")
        self.source, self.field, self.reason = source, field, reason


@dataclass(frozen=True)
class ScenarioPartition:
    number: int
    name: str
    type: str
    blocks: int | None = None


@dataclass(frozen=True)
class ScenarioDrive:
    """Further SCSI drive as LUN file ``<name>.s<ID><LUN>`` (Spec 024, data-model.md)."""

    scsi_id: int
    lun: int
    size_bytes: int
    in_table: bool = True

    @property
    def file_suffix(self) -> str:
        return f"s{self.scsi_id}{self.lun}"

    @property
    def blocks(self) -> int:
        return self.size_bytes // 512


CREATE, DELETE = "create", "delete"


@dataclass(frozen=True)
class ScenarioStep:
    """One step: create or delete a partition (Spec 022, data-model.md).

    When deleting, the loader sets ``name`` to the name of the partition that
    uses the number at this point.
    """

    action: str
    number: int
    name: str
    type: str | None = None
    blocks: int | None = None

    @property
    def partition(self) -> ScenarioPartition:
        if self.action != CREATE or self.type is None:
            raise ValueError("nur Anlegeschritte beschreiben eine Partition")
        return ScenarioPartition(self.number, self.name, self.type, self.blocks)

    @classmethod
    def create(cls, partition: ScenarioPartition) -> ScenarioStep:
        return cls(CREATE, partition.number, partition.name, partition.type, partition.blocks)


@dataclass(frozen=True)
class DeletedEntry:
    """Number that is deleted after all steps and not used again."""

    number: int
    name: str


@dataclass(frozen=True)
class ScenarioRemoval:
    """A drive that „add drive“ removes again (Spec 027, data-model.md)."""

    scsi_id: int
    lun: int


COMPOSE, REINSTALL = "compose", "reinstall"
INSTALL_MODES = (COMPOSE, REINSTALL)


@dataclass(frozen=True)
class ScenarioInstall:
    """One installation of HD-DOS with its steps (Spec 026, data-model.md)."""

    start_block: int
    steps: tuple[ScenarioStep, ...] = ()
    partitions: tuple[ScenarioPartition, ...] = ()
    deleted: tuple[DeletedEntry, ...] = ()
    uses_steps: bool = False
    clear_below: bool = True
    expect_error: str | None = None


@dataclass(frozen=True)
class Scenario:
    name: str
    description: str
    image_size_bytes: int
    # Partitions in use after all steps, in the order they were created.
    partitions: tuple[ScenarioPartition, ...] = ()
    expected_hints: tuple[str, ...] = ()
    expect_beyond_end: bool = False
    disk_size_bytes: int | None = None
    steps: tuple[ScenarioStep, ...] = ()
    deleted: tuple[DeletedEntry, ...] = ()
    uses_steps: bool = False
    start_block: int | None = None
    # Further drives in the order of the scenario file (Spec 024).
    drives: tuple[ScenarioDrive, ...] = ()
    # The delete steps do not change the partition table (Spec 024, delete bug).
    delete_fails: bool = False
    # Number of drives with in_table that are added before the partition steps;
    # None = all (Spec 024).
    drives_before_steps: int | None = None
    # Spec 026: two installations; partitions are then the ones visible to HD-DOS.
    install_mode: str | None = None
    installs: tuple[ScenarioInstall, ...] = ()
    # Spec 027: drives removed again after all steps, in file order.
    removed_drives: tuple[ScenarioRemoval, ...] = ()

    @property
    def final_drive_order(self) -> tuple[tuple[int, int], ...]:
        """Drive map at the end: ID 0/LUN 0, the drives with ``in_table`` without the removed ones."""
        removed = {(r.scsi_id, r.lun) for r in self.removed_drives}
        return ((0, 0),) + tuple((d.scsi_id, d.lun) for d in self.table_drives
                                 if (d.scsi_id, d.lun) not in removed)

    @property
    def table_drives(self) -> tuple[ScenarioDrive, ...]:
        """Drives with ``in_table`` in scenario order (= order of the drive map)."""
        return tuple(drive for drive in self.drives if drive.in_table)

    @property
    def drives_before_count(self) -> int:
        """How many drives are added before the partition steps."""
        return len(self.table_drives) if self.drives_before_steps is None else self.drives_before_steps

    def __post_init__(self) -> None:
        if not self.steps and self.partitions and not self.installs:
            object.__setattr__(self, "steps", tuple(ScenarioStep.create(p) for p in self.partitions))

    @property
    def vice_fixed_size(self) -> int:
        """Value for ``-drive8fixedsize``: 0 = disk size from the file."""
        return self.disk_size_bytes or 0

    @property
    def install_start_block(self) -> int:
        """Start block for ``create sys``: from the scenario file or the default 384."""
        if self.installs:
            return self.installs[0].start_block
        return DEFAULT_START_BLOCK if self.start_block is None else self.start_block

    @property
    def disk_blocks(self) -> int:
        """Disk size for VICE in 512-byte blocks."""
        return (self.disk_size_bytes or self.image_size_bytes) // 512


def parse_size(value: Any, source: str, field: str = "image_size") -> int:
    if isinstance(value, bool):
        raise ScenarioError(source, field, "Zahl oder Text wie \"32 MiB\" erwartet")
    if isinstance(value, int):
        size = value
    else:
        match = re.fullmatch(r"\s*(\d+)\s*([A-Za-z]*)\s*", str(value))
        if not match or match.group(2).upper() not in _SIZE_UNITS:
            raise ScenarioError(source, field, f"unbekannte Größe {value!r}")
        size = int(match.group(1)) * _SIZE_UNITS[match.group(2).upper()]
    if size <= 0 or size % 512:
        raise ScenarioError(source, field, f"{size} ist kein positives Vielfaches von 512")
    return size


def _partition(raw: Any, index: int, source: str, field: str | None = None,
               extra_keys: frozenset[str] = frozenset()) -> ScenarioPartition:
    field = field or f"partition[{index}]"
    if not isinstance(raw, Mapping):
        raise ScenarioError(source, field, "Tabelle erwartet")
    unknown = set(raw) - {"number", "name", "type", "blocks"} - extra_keys
    if unknown:
        raise ScenarioError(source, field, f"unbekannte Schlüssel {sorted(unknown)}")
    number = raw.get("number")
    if not isinstance(number, int) or isinstance(number, bool) or not 1 <= number <= 254:
        raise ScenarioError(source, f"{field}.number", f"{number!r} liegt nicht in 1–254")
    name = raw.get("name")
    if not isinstance(name, str) or not PARTITION_NAME_PATTERN.match(name):
        raise ScenarioError(source, f"{field}.name", f"{name!r}: 1–16 Zeichen aus A–Z, 0–9, Leerzeichen, . - _")
    kind = raw.get("type")
    if kind not in TYPES:
        raise ScenarioError(source, f"{field}.type", f"{kind!r} ist unbekannt ({', '.join(TYPES)})")
    blocks = raw.get("blocks")
    if kind == "native":
        if not isinstance(blocks, int) or isinstance(blocks, bool) or blocks < NATIVE_STEP or blocks % NATIVE_STEP:
            raise ScenarioError(source, f"{field}.blocks", f"{blocks!r}: Vielfaches von {NATIVE_STEP}, mindestens {NATIVE_STEP}")
    elif blocks is not None:
        raise ScenarioError(source, f"{field}.blocks", f"nur bei native erlaubt, nicht bei {kind}")
    return ScenarioPartition(number, name, kind, blocks)


def _number(raw: Mapping[str, Any], field: str, source: str) -> int:
    number = raw.get("number")
    if not isinstance(number, int) or isinstance(number, bool) or not 1 <= number <= 254:
        if number == 0:
            raise ScenarioError(source, field, "Systempartition 0 lässt sich nicht löschen")
        raise ScenarioError(source, field, f"{number!r} liegt nicht in 1–254")
    return number


def _steps(raw_steps: Any, source: str, prefix: str = "") -> tuple[ScenarioStep, ...]:
    """Check the steps and play them on the used numbers (FR-003)."""
    if not isinstance(raw_steps, list):
        raise ScenarioError(source, f"{prefix}step", "Liste von [[step]] erwartet")
    used: dict[int, str] = {}
    steps: list[ScenarioStep] = []
    for index, raw in enumerate(raw_steps):
        field = f"{prefix}step[{index}]"
        if not isinstance(raw, Mapping):
            raise ScenarioError(source, field, "Tabelle erwartet")
        action = raw.get("action")
        if action == CREATE:
            partition = _partition(raw, index, source, field, frozenset({"action"}))
            if partition.number in used:
                raise ScenarioError(source, f"{field}.number",
                                    f"Partition {partition.number} ist zu diesem Zeitpunkt schon belegt")
            used[partition.number] = partition.name
            steps.append(ScenarioStep.create(partition))
        elif action == DELETE:
            unknown = set(raw) - {"action", "number"}
            if unknown:
                raise ScenarioError(source, field, f"unbekannte Schlüssel {sorted(unknown)}")
            number = _number(raw, f"{field}.number", source)
            if number not in used:
                raise ScenarioError(source, f"{field}.number", f"Partition {number} ist zu diesem Zeitpunkt nicht belegt")
            steps.append(ScenarioStep(DELETE, number, used.pop(number)))
        else:
            raise ScenarioError(source, f"{field}.action", f"{action!r}: create oder delete erwartet")
    return tuple(steps)


def _final_state(steps: Sequence[ScenarioStep]) -> tuple[tuple[ScenarioPartition, ...], tuple[DeletedEntry, ...]]:
    """Used partitions in creation order and the remnants left over."""
    occupied: dict[int, ScenarioPartition] = {}
    deleted: dict[int, str] = {}
    for step in steps:
        if step.action == CREATE:
            occupied[step.number] = step.partition
            deleted.pop(step.number, None)
        else:
            del occupied[step.number]
            deleted[step.number] = step.name
    return tuple(occupied.values()), tuple(DeletedEntry(n, deleted[n]) for n in sorted(deleted))


def _start_block(data: Mapping[str, Any], disk_blocks: int, disk_field: str, source: str,
                 name: str = "start_block") -> int | None:
    """Check ``start_block`` and whether the disk is big enough for it (Spec 023, data-model.md)."""
    start = data.get("start_block")
    if start is not None:
        if not isinstance(start, int) or isinstance(start, bool):
            raise ScenarioError(source, name, f"{start!r}: ganze Zahl erwartet")
        if start % START_BLOCK_STEP:
            raise ScenarioError(source, name, f"{start} ist kein Vielfaches von {START_BLOCK_STEP}")
        if not 0 <= start <= MAX_START_BLOCK:
            raise ScenarioError(source, name, f"{start} liegt nicht in 0–{MAX_START_BLOCK}")
    effective = DEFAULT_START_BLOCK if start is None else start
    if effective > disk_blocks - BLOCKS_AFTER_START:
        field = name if start is not None else disk_field
        raise ScenarioError(source, field, (
            f"{effective} lässt hinter dem System keine {BLOCKS_AFTER_START} Blöcke frei "
            f"(Platte: {disk_blocks} Blöcke)"))
    return start


def _whole(value: Any, low: int, high: int) -> TypeGuard[int]:
    return isinstance(value, int) and not isinstance(value, bool) and low <= value <= high


def _drives(raw_drives: Any, source: str) -> tuple[ScenarioDrive, ...]:
    """Check ``[[drive]]`` (Spec 024, data-model.md „Prüfung beim Laden“)."""
    if not isinstance(raw_drives, list):
        raise ScenarioError(source, "drive", "Liste von [[drive]] erwartet")
    drives: list[ScenarioDrive] = []
    seen: set[tuple[int, int]] = set()
    for index, raw in enumerate(raw_drives):
        field = f"drive[{index}]"
        if not isinstance(raw, Mapping):
            raise ScenarioError(source, field, "Tabelle erwartet")
        unknown = set(raw) - {"id", "lun", "size", "in_table"}
        if unknown:
            raise ScenarioError(source, field, f"unbekannte Schlüssel {sorted(unknown)}")
        scsi_id, lun = raw.get("id"), raw.get("lun")
        if not _whole(scsi_id, 0, MAX_SCSI_ID):
            raise ScenarioError(source, f"{field}.id", f"{scsi_id!r} liegt nicht in 0–{MAX_SCSI_ID}")
        if not _whole(lun, 0, MAX_LUN):
            raise ScenarioError(source, f"{field}.lun", f"{lun!r} liegt nicht in 0–{MAX_LUN}")
        if (scsi_id, lun) == (0, 0):
            raise ScenarioError(source, field, "ID 0/LUN 0 ist die DHD-Datei selbst")
        if (scsi_id, lun) in seen:
            raise ScenarioError(source, field, f"ID {scsi_id}/LUN {lun} ist doppelt")
        seen.add((scsi_id, lun))
        if "size" not in raw:
            raise ScenarioError(source, f"{field}.size", "fehlt")
        size = parse_size(raw["size"], source, f"{field}.size")
        in_table = raw.get("in_table", True)
        if not isinstance(in_table, bool):
            raise ScenarioError(source, f"{field}.in_table", "true oder false erwartet")
        drives.append(ScenarioDrive(scsi_id, lun, size, in_table))
    if sum(drive.in_table for drive in drives) > MAX_TABLE_DRIVES - 1:
        raise ScenarioError(source, "drive",
                            f"höchstens {MAX_TABLE_DRIVES - 1} weitere Laufwerke in der Laufwerkstabelle")
    return tuple(drives)


def _partitions_and_steps(data: Mapping[str, Any], source: str, prefix: str = "") -> tuple[
        tuple[ScenarioStep, ...], tuple[ScenarioPartition, ...], tuple[DeletedEntry, ...], bool]:
    """``[[partition]]`` or ``[[step]]`` of a table: steps, final state, remnants, uses_steps."""
    if "partition" in data and "step" in data:
        raise ScenarioError(source, prefix.rstrip(".") or "(Datei)", "entweder [[partition]] oder [[step]], nicht beides")
    if "step" in data:
        steps = _steps(data["step"], source, prefix)
        partitions, deleted = _final_state(steps)
        return steps, partitions, deleted, True
    raw_partitions = data.get("partition", [])
    if not isinstance(raw_partitions, list):
        raise ScenarioError(source, f"{prefix}partition", "Liste von [[partition]] erwartet")
    partitions = tuple(_partition(raw, index, source, f"{prefix}partition[{index}]")
                       for index, raw in enumerate(raw_partitions))
    seen: set[int] = set()
    for index, partition in enumerate(partitions):
        if partition.number in seen:
            raise ScenarioError(source, f"{prefix}partition[{index}].number", f"{partition.number} ist doppelt")
        seen.add(partition.number)
    return tuple(ScenarioStep.create(p) for p in partitions), partitions, (), False


def _removals(raw_removals: Any, drives: Sequence[ScenarioDrive], source: str) -> tuple[ScenarioRemoval, ...]:
    """Check ``[[remove_drive]]`` (Spec 027, data-model.md „Prüfung beim Laden“)."""
    if not drives:
        raise ScenarioError(source, "remove_drive", "braucht [[drive]]")
    if not isinstance(raw_removals, list):
        raise ScenarioError(source, "remove_drive", "Liste von [[remove_drive]] erwartet")
    by_key = {(d.scsi_id, d.lun): d for d in drives}
    removals: list[ScenarioRemoval] = []
    for index, raw in enumerate(raw_removals):
        field = f"remove_drive[{index}]"
        if not isinstance(raw, Mapping):
            raise ScenarioError(source, field, "Tabelle erwartet")
        unknown = set(raw) - {"id", "lun"}
        if unknown:
            raise ScenarioError(source, field, f"unbekannte Schlüssel {sorted(unknown)}")
        scsi_id, lun = raw.get("id"), raw.get("lun")
        if not _whole(scsi_id, 0, MAX_SCSI_ID):
            raise ScenarioError(source, f"{field}.id", f"{scsi_id!r} liegt nicht in 0–{MAX_SCSI_ID}")
        if not _whole(lun, 0, MAX_LUN):
            raise ScenarioError(source, f"{field}.lun", f"{lun!r} liegt nicht in 0–{MAX_LUN}")
        if (scsi_id, lun) == (0, 0):
            raise ScenarioError(source, field, "das Systemlaufwerk ID 0/LUN 0 lässt sich nicht entfernen")
        drive = by_key.get((scsi_id, lun))
        if drive is None:
            raise ScenarioError(source, field, f"ID {scsi_id}/LUN {lun} steht nicht in [[drive]]")
        if not drive.in_table:
            raise ScenarioError(source, field, f"ID {scsi_id}/LUN {lun} hat in_table = false")
        if any((r.scsi_id, r.lun) == (scsi_id, lun) for r in removals):
            raise ScenarioError(source, field, f"ID {scsi_id}/LUN {lun} ist doppelt")
        removals.append(ScenarioRemoval(scsi_id, lun))
    return tuple(removals)


_TOP_LEVEL_WITHOUT_INSTALL = ("start_block", "partition", "step", "drive", "drives_before_steps", "delete_fails",
                              "remove_drive")


def _installs(data: Mapping[str, Any], disk_blocks: int, disk_field: str, source: str) -> tuple[
        str, tuple[ScenarioInstall, ...]]:
    """Check ``install_mode`` and ``[[install]]`` (Spec 026, data-model.md „Prüfung beim Laden“)."""
    for key in _TOP_LEVEL_WITHOUT_INSTALL:
        if key in data:
            raise ScenarioError(source, "install", f"nicht zusammen mit {key} auf oberster Ebene")
    mode = data.get("install_mode")
    if mode is None:
        raise ScenarioError(source, "install_mode", "fehlt (compose oder reinstall)")
    if mode not in INSTALL_MODES:
        raise ScenarioError(source, "install_mode", f"{mode!r}: compose oder reinstall erwartet")
    raw_installs = data["install"]
    if not isinstance(raw_installs, list):
        raise ScenarioError(source, "install", "Liste von [[install]] erwartet")
    if len(raw_installs) != 2:
        raise ScenarioError(source, "install", f"genau 2 Installationen erwartet, nicht {len(raw_installs)}")
    installs: list[ScenarioInstall] = []
    for index, raw in enumerate(raw_installs):
        installs.append(_install(raw, index, installs[0] if installs else None, mode, disk_blocks, disk_field,
                                 source))
    return mode, tuple(installs)


def _install(raw: Any, index: int, first: ScenarioInstall | None, mode: str, disk_blocks: int, disk_field: str,
             source: str) -> ScenarioInstall:
    """Check one ``[[install]]`` table; ``first`` is the installation before it, if any."""
    field = f"install[{index}]"
    if not isinstance(raw, Mapping):
        raise ScenarioError(source, field, "Tabelle erwartet")
    unknown = set(raw) - {"start_block", "partition", "step", "clear_below", "expect_error"}
    if unknown:
        raise ScenarioError(source, field, f"unbekannte Schlüssel {sorted(unknown)}")
    if "start_block" not in raw:
        raise ScenarioError(source, f"{field}.start_block", "fehlt")
    start = _start_block(raw, disk_blocks, disk_field, source, f"{field}.start_block")
    if start is None:  # TOML has no null; the key was checked above
        raise ScenarioError(source, f"{field}.start_block", "fehlt")
    if first is not None and start <= first.start_block:
        raise ScenarioError(source, f"{field}.start_block",
                            f"{start} muss über dem Startblock der ersten Installation "
                            f"({first.start_block}) liegen")
    steps, partitions, deleted, uses_steps = _partitions_and_steps(raw, source, f"{field}.")
    clear_below, expect_error = _install_options(raw, index, mode, bool(steps), source)
    return ScenarioInstall(start, steps, partitions, deleted, uses_steps, clear_below, expect_error)


def _install_options(raw: Mapping[str, Any], index: int, mode: str, has_steps: bool, source: str) -> tuple[
        bool, str | None]:
    """``clear_below`` and ``expect_error`` of an installation: only for the second one with reinstall."""
    field = f"install[{index}]"
    clear_below = raw.get("clear_below", True)
    expect_error = raw.get("expect_error")
    for key in ("clear_below", "expect_error"):
        if key in raw and index == 0:
            raise ScenarioError(source, f"{field}.{key}", "nur bei der zweiten Installation erlaubt")
        if key in raw and mode != REINSTALL:
            raise ScenarioError(source, f"{field}.{key}", "nur bei reinstall erlaubt")
    if not isinstance(clear_below, bool):
        raise ScenarioError(source, f"{field}.clear_below", "true oder false erwartet")
    if expect_error is not None:
        if not isinstance(expect_error, str) or not expect_error.strip():
            raise ScenarioError(source, f"{field}.expect_error", "Text erwartet, nicht leer")
        if has_steps:
            raise ScenarioError(source, f"{field}.expect_error",
                                "nur ohne Partitionen: nach dem Abbruch antwortet die HD nicht")
    return clear_below, expect_error.strip() if expect_error else None


_TOP_LEVEL_KEYS = frozenset({"description", "image_size", "disk_size", "expect_beyond_end", "expected_hints",
                             "partition", "step", "start_block", "drive", "delete_fails",
                             "drives_before_steps", "install", "install_mode", "remove_drive"})


def scenario_from_dict(data: Mapping[str, Any], name: str, source: str | None = None) -> Scenario:
    """Check the content of a scenario file and build the scenario (FR-009).

    The checks run in a fixed order; with several errors in one file the first one is reported.
    """
    source = source or f"{name}.toml"
    description = _check_name_and_keys(data, name, source)
    size, disk_size = _image_sizes(data, source)
    disk_blocks = (disk_size or size) // 512
    disk_field = "disk_size" if disk_size else "image_size"
    if "install" not in data and "install_mode" in data:
        raise ScenarioError(source, "install_mode", "braucht [[install]]")
    if "install" in data:
        mode, installs = _installs(data, disk_blocks, disk_field, source)
        start_block = None
    else:
        mode, installs = None, ()
        start_block = _start_block(data, disk_blocks, disk_field, source)
    hints, beyond = _hints_and_beyond(data, source)
    steps, partitions, deleted, uses_steps, delete_fails = _top_level_steps(data, source)
    drives, before = _drives_before(data, source)
    removed = _removals(data["remove_drive"], drives, source) if "remove_drive" in data else ()
    if installs:
        partitions = _visible_after_installs(mode, installs, source)
        steps, deleted = (), ()
    if beyond and not partitions:
        raise ScenarioError(source, "expect_beyond_end", "braucht mindestens eine Partition")
    return Scenario(name, description, size, partitions, hints, beyond, disk_size,
                    steps, deleted, uses_steps, start_block, drives, delete_fails, before, mode, installs,
                    removed)


def _check_name_and_keys(data: Mapping[str, Any], name: str, source: str) -> str:
    """Name of the file, unknown keys and the description; return the description without spaces around it."""
    if not NAME_PATTERN.match(name):
        raise ScenarioError(source, "name", f"{name!r}: nur a–z, 0–9 und _")
    unknown = set(data) - _TOP_LEVEL_KEYS
    if unknown:
        raise ScenarioError(source, "(Datei)", f"unbekannte Schlüssel {sorted(unknown)}")
    description = data.get("description")
    if not isinstance(description, str) or not description.strip():
        raise ScenarioError(source, "description", "darf nicht leer sein")
    return description.strip()


def _image_sizes(data: Mapping[str, Any], source: str) -> tuple[int, int | None]:
    """``image_size`` and the optional ``disk_size``, which must not be smaller."""
    if "image_size" not in data:
        raise ScenarioError(source, "image_size", "fehlt")
    size = parse_size(data["image_size"], source)
    disk_size = parse_size(data["disk_size"], source, "disk_size") if "disk_size" in data else None
    if disk_size is not None and disk_size < size:
        raise ScenarioError(source, "disk_size", "darf nicht kleiner als image_size sein")
    return size, disk_size


def _hints_and_beyond(data: Mapping[str, Any], source: str) -> tuple[tuple[str, ...], bool]:
    """``expected_hints`` and ``expect_beyond_end``."""
    hints = data.get("expected_hints", [])
    if not isinstance(hints, list) or not all(isinstance(h, str) and h.strip() for h in hints):
        raise ScenarioError(source, "expected_hints", "Liste nicht leerer Texte erwartet")
    beyond = data.get("expect_beyond_end", False)
    if not isinstance(beyond, bool):
        raise ScenarioError(source, "expect_beyond_end", "true oder false erwartet")
    return tuple(hints), beyond


def _top_level_steps(data: Mapping[str, Any], source: str) -> tuple[
        tuple[ScenarioStep, ...], tuple[ScenarioPartition, ...], tuple[DeletedEntry, ...], bool, bool]:
    """``[[partition]]`` or ``[[step]]`` at the top level with ``delete_fails``.

    Return steps, final state, remnants, uses_steps and delete_fails. With
    ``delete_fails`` the deletions fail in HD-Tools, so the final state only
    comes from the create steps.
    """
    if "partition" in data and "step" in data:
        raise ScenarioError(source, "(Datei)", "entweder [[partition]] oder [[step]], nicht beides")
    uses_steps = "step" in data
    delete_fails = data.get("delete_fails", False)
    if not isinstance(delete_fails, bool):
        raise ScenarioError(source, "delete_fails", "true oder false erwartet")
    if delete_fails and not uses_steps:
        raise ScenarioError(source, "delete_fails", "braucht [[step]]")
    steps, partitions, deleted, uses_steps = _partitions_and_steps(data, source)
    if delete_fails:
        actions = [step.action for step in steps]
        if DELETE not in actions:
            raise ScenarioError(source, "delete_fails", "braucht mindestens einen Löschschritt")
        if CREATE in actions[actions.index(DELETE):]:
            raise ScenarioError(source, "delete_fails", "Löschschritte nur am Ende")
        partitions, deleted = _final_state([step for step in steps if step.action == CREATE])
    return steps, partitions, deleted, uses_steps, delete_fails


def _drives_before(data: Mapping[str, Any], source: str) -> tuple[tuple[ScenarioDrive, ...], int | None]:
    """``[[drive]]`` and ``drives_before_steps``."""
    drives = _drives(data["drive"], source) if "drive" in data else ()
    before = data.get("drives_before_steps")
    if before is not None:
        if not drives:
            raise ScenarioError(source, "drives_before_steps", "braucht [[drive]]")
        in_table = sum(drive.in_table for drive in drives)
        if not _whole(before, 0, in_table):
            raise ScenarioError(source, "drives_before_steps",
                                f"{before!r} liegt nicht in 0–{in_table} (Laufwerke mit in_table)")
    return drives, before


def _visible_after_installs(mode: str | None, installs: Sequence[ScenarioInstall], source: str) -> tuple[
        ScenarioPartition, ...]:
    """The partitions visible after two installations.

    According to the preliminary test, visible are: when composing, the lower
    system (R4), after an aborted reinstallation nothing (R3), otherwise the
    new system.
    """
    if installs[1].clear_below is False and installs[1].start_block == 0:
        raise ScenarioError(source, "install[1].start_block", "clear_below = false braucht einen Startblock über 0")
    if mode == COMPOSE:
        return installs[0].partitions
    if installs[1].expect_error:
        return ()
    return installs[1].partitions


def load_scenario(path: Path) -> Scenario:
    import tomllib

    path = Path(path)
    with path.open("rb") as handle:
        try:
            data = tomllib.load(handle)
        except tomllib.TOMLDecodeError as error:
            raise ScenarioError(path.name, "(Datei)", str(error)) from None
    return scenario_from_dict(data, path.stem, path.name)


def load_all(directory: Path = SCENARIO_DIR) -> dict[str, Scenario]:
    return {path.stem: load_scenario(path) for path in sorted(Path(directory).glob("*.toml"))}
