"""Deliberately damaged copies of real images (Spec 025, contracts/mutation-catalog.md).

Test helper without pytest: location of the evaluated structures of an
undamaged image, building blocks for damages, the catalog and the comparison
with the expected result. Only a copy in the test folder is ever damaged,
never a file under ``test_data/``.

Only the standard library and ``cmd_partitionscout``; runs with Python 3.10.
"""

from __future__ import annotations

import functools
from dataclasses import dataclass, field
from pathlib import Path
from collections.abc import Callable, Iterator

import real_images
from cmd_partitionscout.analysis_log import ERROR, HINT, INFO
from cmd_partitionscout.dhd_analysis import CMD_HD_SIGNATURE, find_cmd_hd_signature
from cmd_partitionscout.disk_set import DRIVE_MAP_OFFSET, find_lun_files, partition_placements
from cmd_partitionscout.partition_table import (
    CMD_SECTOR_SIZE,
    PARTITION_ENTRY_SIZE,
    PARTITION_TABLE_ENTRY_COUNT,
    read_partition_table,
)

TEST_DATA = Path(__file__).resolve().parent.parent / "test_data"
BLOCK = 512

# Location in the configuration block relative to X*$200 (dev_block.py, disk_set.py, partition_table.py)
CONFIG_BLOCK = (0x400, 0x600)
OS_ENTRY_SIZE = 0x40
DEVICE_ADDRESS = 0x5E1
TABLE_POINTER = 0x5E6
SIGNATURE = 0x5F0
DRIVE_START_PLANES = (0x38, 0x70, 0xA8)   # Start block of a slot: high, mid, low

# Fields of a partition entry (partition_table.py)
ENTRY_FIELDS = {
    "link": (0, 2),
    "type": (2, 3),
    "name": (5, 21),
    "start": (21, 24),
    "size": (30, 32),
}

# Kinds according to FR-003
TRUNCATE = "truncate"
SET_BYTES = "set_bytes"
STRUCTURE = "structure"
LUN_FILE = "lun_file"
KINDS = (TRUNCATE, SET_BYTES, STRUCTURE, LUN_FILE)


# --- structures (data-model.md: Structures) --------------------------------

@dataclass(frozen=True)
class Structures:
    """Location of the structures of an undamaged image, from its evaluation."""

    path: Path
    x_blocks: int
    files: tuple[tuple[str, int], ...]                 # (file name, size in bytes)
    table_sectors: tuple[int, ...]                     # Byte position per table sector
    partitions: dict = field(default_factory=dict)     # Number -> (start, size) in blocks

    @property
    def cmd_start(self) -> int:
        return self.x_blocks * BLOCK

    @property
    def signature(self) -> tuple[int, int]:
        start = self.cmd_start + SIGNATURE
        return start, start + len(CMD_HD_SIGNATURE)

    @property
    def config_block(self) -> tuple[int, int]:
        return self.cmd_start + CONFIG_BLOCK[0], self.cmd_start + CONFIG_BLOCK[1]

    def os_entry(self, index: int) -> int:
        return self.cmd_start + CONFIG_BLOCK[0] + index * OS_ENTRY_SIZE

    @property
    def device_address(self) -> int:
        return self.cmd_start + DEVICE_ADDRESS

    @property
    def table_pointer(self) -> int:
        return self.cmd_start + TABLE_POINTER

    def drive_slot(self, slot: int) -> int:
        """Byte with ID (bits 7–4) and LUN (bits 3–0) of slot ``slot``."""
        return self.cmd_start + DRIVE_MAP_OFFSET + slot

    def drive_slot_start(self, slot: int) -> tuple[int, int, int]:
        """Byte positions of high, mid and low of the start block of slot ``slot``."""
        base = self.cmd_start + DRIVE_MAP_OFFSET + slot
        return tuple(base + plane for plane in DRIVE_START_PLANES)

    def table_sector(self, index: int) -> tuple[int, int]:
        if not 0 <= index < len(self.table_sectors):
            raise ValueError(f"{self.path.name}: Tabellensektor {index} gibt es nicht")
        start = self.table_sectors[index]
        return start, start + CMD_SECTOR_SIZE

    def entry(self, number: int) -> tuple[int, int]:
        sector_start, _ = self.table_sector(number // PARTITION_TABLE_ENTRY_COUNT)
        start = sector_start + (number % PARTITION_TABLE_ENTRY_COUNT) * PARTITION_ENTRY_SIZE
        return start, start + PARTITION_ENTRY_SIZE

    def entry_field(self, number: int, name: str) -> tuple[int, int]:
        start, _ = self.entry(number)
        low, high = ENTRY_FIELDS[name]
        return start + low, start + high

    def partition(self, number: int) -> tuple[int, int]:
        if number not in self.partitions:
            raise ValueError(f"{self.path.name}: Partition {number} gibt es nicht")
        return self.partitions[number]

    def file_size(self, suffix: str) -> int:
        for name, size in self.files:
            if name.endswith("." + suffix):
                return size
        raise ValueError(f"{self.path.name}: keine Datei mit Endung .{suffix}")


@functools.cache
def structures(path: Path) -> Structures:
    """Evaluate the undamaged image; error if that does not fully succeed."""
    path = Path(path)
    signature = find_cmd_hd_signature(path)
    if signature.x_blocks is None:
        raise ValueError(f"{path.name}: keine CMD-HD-Signatur im Original")
    table = read_partition_table(path, signature.x_blocks * BLOCK)
    if table.status != "success":
        raise ValueError(f"{path.name}: Partitionstabelle im Original nicht lesbar ({table.status})")
    return Structures(
        path=path,
        x_blocks=signature.x_blocks,
        files=tuple((lun.path.name, lun.size_bytes) for lun in find_lun_files(path)),
        table_sectors=tuple(sector.byte_offset for sector in table.sectors),
        partitions={p.partition_number: (p.start_scsi_blocks, p.size_scsi_blocks) for p in table.partitions},
    )


# --- building blocks (data-model.md: Mutation.apply) -----------------------

Position = Callable[[Structures], int]
Apply = Callable[[Path, Structures], None]


def _file(directory: Path, s: Structures, suffix: str) -> Path:
    path = directory / f"{s.path.stem}.{suffix}"
    if directory.resolve() == TEST_DATA.resolve() or TEST_DATA.resolve() in path.resolve().parents:
        raise AssertionError(f"Beschädigungen schreiben nie nach test_data/: {path}")
    return path


def truncate(at: Position, suffix: str = "dhd") -> Apply:
    """Truncate the file to ``at(s)`` bytes."""
    def apply(directory: Path, s: Structures) -> None:
        path = _file(directory, s, suffix)
        with path.open("r+b") as handle:
            handle.truncate(at(s))
    return apply


def set_bytes(at: Position, data: bytes | Callable[[bytes], bytes], suffix: str = "dhd", length: int = 1) -> Apply:
    """Overwrite bytes from ``at(s)`` on.

    ``data`` is either the new content or a function that makes the new bytes
    from the old ``length`` bytes (e.g. ``flip``).
    """
    def apply(directory: Path, s: Structures) -> None:
        path = _file(directory, s, suffix)
        offset = at(s)
        with path.open("r+b") as handle:
            if callable(data):
                handle.seek(offset)
                old = handle.read(length)
                new = data(old)
                if len(new) != len(old):
                    raise AssertionError("set_bytes: neue und alte Bytes sind verschieden lang")
            else:
                new = data
            handle.seek(offset)
            handle.write(new)
    return apply


def remove(suffix: str) -> Apply:
    def apply(directory: Path, s: Structures) -> None:
        _file(directory, s, suffix).unlink()
    return apply


def resize(suffix: str, size: Callable[[Structures], int]) -> Apply:
    """Bring the file to ``size(s)`` bytes (truncate or extend with zeros)."""
    def apply(directory: Path, s: Structures) -> None:
        path = _file(directory, s, suffix)
        with path.open("r+b") as handle:
            handle.truncate(size(s))
    return apply


def add_file(suffix: str, size: int) -> Apply:
    def apply(directory: Path, s: Structures) -> None:
        path = _file(directory, s, suffix)
        if path.exists():
            raise AssertionError(f"{path.name} gibt es schon")
        with path.open("wb") as handle:
            handle.truncate(size)
    return apply


def combine(*steps: Apply) -> Apply:
    def apply(directory: Path, s: Structures) -> None:
        for step in steps:
            step(directory, s)
    return apply


def u24(value: int) -> bytes:
    return value.to_bytes(3, "big")


def u16(value: int) -> bytes:
    return value.to_bytes(2, "big")


def flip(byte: bytes) -> bytes:
    return bytes(b ^ 0xFF for b in byte)


# --- catalog entries (data-model.md: Mutation, Expected) -------------------

@dataclass(frozen=True)
class Expected:
    """Expected result of a damage (Spec 025 FR-007, research R3)."""

    step: str
    outcome: dict
    severity: str | None = None          # INFO / HINT / ERROR from analysis_log
    keyword: str | None = None
    open_item: str | None = None         # Keyword in docs/OFFENE_PUNKTE.md


@dataclass(frozen=True)
class Mutation:
    name: str
    scenario: str
    kind: str
    apply: Apply
    expected: Expected
    dhd_only: bool = False
    gui_sample: bool = False

    def __post_init__(self) -> None:
        if self.kind not in KINDS:
            raise ValueError(f"{self.name}: unbekannte Art {self.kind!r}")


def set_files(dhd: Path) -> list[Path]:
    """DHD file and all files with the same stem in the same folder."""
    return sorted(path for path in dhd.parent.iterdir() if path.name.startswith(dhd.stem + "."))


def prepare(mutation: Mutation, pristine_dhd: Path, target_dir: Path) -> Path:
    """Copy the set (or only the DHD file) into ``target_dir`` and damage the copy."""
    target_dir = Path(target_dir)
    if target_dir.resolve() == TEST_DATA.resolve() or TEST_DATA.resolve() in target_dir.resolve().parents:
        raise AssertionError(f"prepare schreibt nie nach test_data/: {target_dir}")
    target_dir.mkdir(parents=True, exist_ok=True)
    sources = [pristine_dhd] if mutation.dhd_only else set_files(pristine_dhd)
    for source in sources:
        real_images.copy_sparse(source, target_dir / source.name)
    mutation.apply(target_dir, structures(Path(pristine_dhd)))
    return target_dir / pristine_dhd.name


# --- systematic sweep (data-model.md: SweepVariant) ------------------------

@dataclass(frozen=True)
class SweepVariant:
    offset: int
    value: int


def sweep_values(original: int) -> tuple[int, ...]:
    """The first three values different from the original from a fixed list (research R1)."""
    values: list[int] = []
    for candidate in (original ^ 0xFF, 0x00, 0xFF, original ^ 0x01, original ^ 0x80):
        if candidate != original and candidate not in values:
            values.append(candidate)
    return tuple(values[:3])


def sweep_variants(path: Path) -> Iterator[SweepVariant]:
    """Every byte of the configuration block and table sector 0 and 1, three values each."""
    s = structures(Path(path))
    regions = [s.config_block, s.table_sector(0), s.table_sector(1)]
    data = Path(path).read_bytes()
    for start, end in regions:
        for offset in range(start, end):
            for value in sweep_values(data[offset]):
                yield SweepVariant(offset, value)


# --- observation and comparison ---------------------------------------------

def observe(log, sources) -> dict:
    """Result of the evaluation in the keys that ``Expected.outcome`` uses."""
    table = sources["table"]
    layouts = sources["layouts"]
    partitions = table.partitions if table is not None and table.status == "success" else ()
    placements = sources.get("placements")
    if placements is None:
        placements = partition_placements(layouts, sources["parts"])
    return {
        "signature": table is not None,
        "dev_block": sources["dev_block"] is not None,
        "table_status": table.status if table is not None else None,
        "partitions": len(partitions),
        # Spec 028: partitions with at least one placement hint (without matching data).
        "beyond": tuple(p.partition_number for p in partitions if p.partition_id in placements),
        # Spec 029: numbers of the remnants of deleted partitions (only with a valid table).
        "deleted": (tuple(d.partition_number for d in table.deleted)
                    if table is not None and table.status == "success" else ()),
        "disks": len(layouts),
        "missing": sum(1 for layout in layouts if layout.missing),
        "errors": log.error_count,
        "hints": log.hint_count,
    }


# --- catalog (contracts/mutation-catalog.md, FR-002/FR-003) ----------------

SIG = "CMD-HD-Signatur suchen"
CONFIG = "Konfigurationsblock lesen"
DRIVES = "Laufwerkstabelle auswerten"
TABLE = "Partitionstabelle lesen"
ARRANGE = "Datenträger anordnen"


def _entry_field(number: int, name: str, offset: int = 0) -> Position:
    return lambda s: s.entry_field(number, name)[0] + offset


def _link(sector: int) -> Position:
    return lambda s: s.table_sector(sector)[0]


def _m(name: str, scenario: str, kind: str, apply: Apply, expected: Expected, **flags) -> Mutation:
    return Mutation(f"{scenario}-{name}", scenario, kind, apply, expected, **flags)


def _catalog() -> tuple[Mutation, ...]:
    """Fixed list of damages; order stable, names unique.

    Result and log entry match the behaviour of the evaluation; where the
    behaviour deliberately stays as it is although it could be improved,
    ``open_item`` names the open point (Spec 025 FR-010).
    """
    T, B, S, L = TRUNCATE, SET_BYTES, STRUCTURE, LUN_FILE
    E = Expected
    no_signature = {"signature": False, "dev_block": False, "partitions": 0}
    beyond_end = {"table_status": "invalid_location", "partitions": 0}
    cut_table = {"table_status": "unexpected_end_of_file", "partitions": 0}
    bad_chain = {"table_status": "invalid_chain", "partitions": 0}
    return (
        # --- truncating ---------------------------------------------------
        _m("laenge-null", "klein", T, truncate(lambda s: 0),
           E(SIG, no_signature, ERROR, "keiner der 0 Stellen")),
        _m("vor-signatur", "klein", T, truncate(lambda s: s.cmd_start),
           E(SIG, no_signature, ERROR, "keiner der")),
        _m("in-signatur", "klein", T, truncate(lambda s: s.signature[0] + 8),
           E(SIG, no_signature, ERROR, "keiner der"), gui_sample=True),
        # Without a complete configuration block the signature cannot be reached either.
        _m("im-konfigurationsblock", "klein", T, truncate(lambda s: s.config_block[0] + 0x100),
           E(SIG, no_signature, ERROR, "keiner der")),
        _m("hinter-konfigurationsblock", "klein", T, truncate(lambda s: s.config_block[1]),
           E(TABLE, {"dev_block": True, **beyond_end}, ERROR, "hinter das Dateiende")),
        _m("vor-tabelle", "klein", T, truncate(lambda s: s.table_sector(0)[0]),
           E(TABLE, beyond_end, ERROR, "hinter das Dateiende")),
        # The first sector must lie completely in the file, otherwise the location already counts as invalid.
        _m("im-tabellensektor-0", "folgesektoren", T, truncate(lambda s: s.table_sector(0)[0] + 100),
           E(TABLE, beyond_end, ERROR, "hinter das Dateiende")),
        _m("vor-folgesektor-minus-1", "folgesektoren", T, truncate(lambda s: s.table_sector(1)[0] - 1),
           E(TABLE, beyond_end, ERROR, "hinter das Dateiende")),
        _m("vor-folgesektor", "folgesektoren", T, truncate(lambda s: s.table_sector(1)[0]),
           E(TABLE, cut_table, ERROR, "endet mitten in der Partitionstabelle")),
        _m("vor-folgesektor-plus-1", "folgesektoren", T, truncate(lambda s: s.table_sector(1)[0] + 1),
           E(TABLE, cut_table, ERROR, "endet mitten in der Partitionstabelle")),
        _m("im-folgesektor", "folgesektoren", T, truncate(lambda s: s.table_sector(1)[0] + 128),
           E(TABLE, cut_table, ERROR, "endet mitten in der Partitionstabelle")),
        _m("hinter-tabelle", "folgesektoren", T, truncate(lambda s: s.table_sector(31)[1]),
           E(TABLE, {"partitions": 4, "beyond": (1, 9, 11)}, HINT, "reicht über")),
        _m("mitten-in-partition", "alle_typen", T,
           truncate(lambda s: (s.partition(2)[0] + s.partition(2)[1] // 2) * BLOCK),
           E(TABLE, {"partitions": 8, "beyond": (2, 4, 5, 6)}, HINT, "reicht über")),
        # The partial last block counts, so partition 6 does not reach beyond the end.
        _m("ein-byte-vor-partitionsende", "alle_typen", T,
           truncate(lambda s: (s.partition(6)[0] + s.partition(6)[1]) * BLOCK - 1),
           E(ARRANGE, {"partitions": 8, "beyond": ()}, HINT, "kein Vielfaches von 512")),
        # Partition 1 lies on disk 0 and ends behind its shortened file
        # (finding B1b from Spec 025, fixed with Spec 028: check per disk).
        _m("dhd-halbiert", "luns_grenze", T, truncate(lambda s: s.file_size("dhd") // 2),
           E(TABLE, {"partitions": 5, "beyond": (1,)}, HINT,
             "über das Ende der Datei luns_grenze.dhd hinaus (ab Block 4096)")),
        # --- single bytes -------------------------------------------------
        _m("signatur-erstes-byte", "klein", B, set_bytes(lambda s: s.signature[0], flip),
           E(SIG, no_signature, ERROR, "keiner der")),
        _m("signatur-letztes-byte", "klein", B, set_bytes(lambda s: s.signature[1] - 1, flip),
           E(SIG, no_signature, ERROR, "keiner der")),
        _m("geraeteadresse", "klein", B, set_bytes(lambda s: s.device_address, b"\xFF"),
           E(CONFIG, {"dev_block": True, "partitions": 4, "errors": 0}, INFO, "ausgewertet",
             open_item="Felder des Konfigurationsblocks auf Plausibilität prüfen")),
        _m("os-eintrag-version", "klein", B, set_bytes(lambda s: s.os_entry(0) + 0x10, b"\x00\x01\x02"),
           E(CONFIG, {"dev_block": True, "partitions": 4, "errors": 0}, INFO, "OS 0")),
        _m("tabellenzeiger-hinter-dateiende", "klein", B, set_bytes(lambda s: s.table_pointer, b"\xFF\xFF"),
           E(TABLE, beyond_end, ERROR, "hinter das Dateiende")),
        # Pointer 0 reads the start of the CMD HD as a table; its chain is invalid.
        _m("tabellenzeiger-null", "klein", B, set_bytes(lambda s: s.table_pointer, b"\x00\x00"),
           E(TABLE, bad_chain, ERROR, "Verkettung")),
        # One sector further the table starts with sector 1; HD-DOS would read the same way.
        _m("tabellenzeiger-plus-1", "folgesektoren", B,
           set_bytes(lambda s: s.table_pointer + 1, lambda old: bytes([(old[0] + 1) & 0xFF])),
           E(TABLE, {"table_status": "success", "partitions": 2, "errors": 0}, INFO, "2 Partitionen")),
        _m("slot-id-ungueltig", "luns_grenze", B, set_bytes(lambda s: s.drive_slot(1), b"\x70"),
           E(DRIVES, {"disks": 3, "missing": 0}, ERROR, "ungültige ID/LUN")),
        _m("slot-lun-ungueltig", "luns_grenze", B, set_bytes(lambda s: s.drive_slot(2), b"\x09"),
           E(DRIVES, {"disks": 3, "missing": 0}, ERROR, "ungültige ID/LUN")),
        _m("slot-doppelt", "luns_grenze", B, set_bytes(lambda s: s.drive_slot(2), b"\x10"),
           E(DRIVES, {"disks": 3, "missing": 0}, ERROR, "doppelt"), gui_sample=True),
        _m("slot-start-rueckwaerts", "luns_grenze", B,
           set_bytes(lambda s: s.drive_slot_start(2)[1], b"\x00"),
           # Spec 028: .s01 now starts at 0; GRENZE lies in its area behind the
           # end of the file (reason (a)), ZWEITE and D41 behind the end of .s10.
           E(DRIVES, {"disks": 3, "beyond": (1, 3, 4)}, ERROR, "Ende vor Start")),
        _m("endmarke-zu-frueh", "luns_grenze", B, set_bytes(lambda s: s.drive_slot(1), b"\xFF"),
           E(ARRANGE, {"disks": 3, "missing": 0, "errors": 0}, HINT, "nicht in der Laufwerkstabelle")),
        _m("slot-mitte-ungueltig", "viele_luns", B, set_bytes(lambda s: s.drive_slot(20), b"\x99"),
           E(DRIVES, {"disks": 54, "missing": 53}, ERROR, "ungültige ID/LUN"), dhd_only=True),
        # Type $00 with name, start and size kept gives a remnant (Spec 029), as after deleting.
        _m("typ-null", "alle_typen", B, set_bytes(_entry_field(4, "type"), b"\x00"),
           E(TABLE, {"partitions": 7, "deleted": (4,), "errors": 0, "hints": 0}, INFO,
             "Rest einer gelöschten Partition")),
        _m("typ-unbekannt", "alle_typen", B, set_bytes(_entry_field(4, "type"), b"\x42"),
           E(TABLE, {"partitions": 8, "errors": 0}, INFO, "Typ Unbekannt"), gui_sample=True),
        _m("name-steuerzeichen", "alle_typen", B, set_bytes(_entry_field(1, "name"), b"\x0D\x00\x07\x1B"),
           E(TABLE, {"partitions": 8, "errors": 0, "hints": 0}, INFO, "8 Partitionen")),
        _m("start-geaendert", "klein", B,
           set_bytes(_entry_field(3, "start", 2), lambda old: bytes([old[0] ^ 0x10])),
           E(TABLE, {"partitions": 4, "errors": 0, "hints": 0}, INFO, "Start bei Block 2486")),
        # Spec 029 (US4): still taken over, but with a hint.
        _m("groesse-null", "alle_typen", B, set_bytes(_entry_field(4, "size"), b"\x00\x00"),
           E(TABLE, {"partitions": 8, "errors": 0, "hints": 1}, HINT, "0 Blöcke groß")),
        # --- structure errors ---------------------------------------------
        # Without $FF in slot 1 the next free slot ($FF, start $FFFFFF) counts as the end marker.
        _m("endmarke-fehlt", "klein", S, set_bytes(lambda s: s.drive_slot(1), b"\x00"),
           E(DRIVES, {"disks": 1, "partitions": 4}, ERROR, "doppelt")),
        _m("endmarke-fehlt", "viele_luns", S, set_bytes(lambda s: s.drive_slot(55), b"\x00"),
           E(DRIVES, {"disks": 55, "missing": 54}, ERROR, "keine Endmarke"), dhd_only=True),
        _m("kette-selbstverweis", "folgesektoren", S, set_bytes(_link(1), b"\x01\x01"),
           E(TABLE, bad_chain, ERROR, "Verkettung")),
        _m("kette-rueckverweis", "folgesektoren", S, set_bytes(_link(1), b"\x01\x00"),
           E(TABLE, bad_chain, ERROR, "Verkettung"), gui_sample=True),
        _m("kette-track-ungueltig", "folgesektoren", S, set_bytes(_link(0), b"\x02\x01"),
           E(TABLE, bad_chain, ERROR, "Verkettung")),
        _m("kette-sektor-zu-gross", "folgesektoren", S, set_bytes(_link(0), b"\x01\x20"),
           E(TABLE, bad_chain, ERROR, "Verkettung")),
        # Only 00 FF ends the chain (partition_table.py).
        _m("kette-endet-mit-00-00", "folgesektoren", S, set_bytes(_link(1), b"\x00\x00"),
           E(TABLE, bad_chain, ERROR, "Verkettung")),
        # 00 FF in the first sector ends the table regularly; partitions from number 8 on are then missing.
        _m("kette-endet-frueh", "folgesektoren", S, set_bytes(_link(0), b"\x00\xFF"),
           E(TABLE, {"table_status": "success", "partitions": 2, "errors": 0}, INFO, "2 Partitionen")),
        _m("ueberlappung", "alle_typen", S, set_bytes(_entry_field(1, "start"), u24(528)),
           E(TABLE, {"partitions": 8, "beyond": ()}, HINT, "überschneiden"), gui_sample=True),
        _m("hinter-dateiende", "alle_typen", S, set_bytes(_entry_field(6, "start"), u24(65500)),
           E(TABLE, {"partitions": 8, "beyond": (6,)}, HINT, "reicht über")),
        _m("hinter-allen-laufwerken", "luns_grenze", S, set_bytes(_entry_field(4, "start"), u24(20000)),
           E(TABLE, {"partitions": 5, "beyond": (4,)}, HINT, "reicht über")),
        _m("zweite-systempartition", "alle_typen", S, set_bytes(_entry_field(6, "type"), b"\xFF"),
           E(TABLE, {"partitions": 7, "errors": 0}, HINT, "Nur Partition 0")),
        _m("systempartition-anderer-start", "alle_typen", S, set_bytes(_entry_field(0, "start"), u24(512)),
           E(TABLE, {"partitions": 7, "errors": 0}, HINT, "nicht am Anfang der CMD-HD")),
        _m("riesige-partition", "hinter_dateiende", S, set_bytes(_entry_field(1, "size"), b"\xFF\xFF"),
           E(TABLE, {"partitions": 3, "beyond": (1, 2)}, HINT, "überschneiden")),
        # --- LUN files ---------------------------------------------------
        _m("s01-fehlt", "luns_grenze", L, remove("s01"),
           E(ARRANGE, {"disks": 3, "missing": 1, "beyond": (3, 4)}, ERROR, "luns_grenze.s01 fehlt")),
        # Partitions 1–3 lie (partly) on the missing disk in the middle
        # (finding B2 from Spec 025, fixed with Spec 028).
        _m("s10-fehlt", "luns_grenze", L, remove("s10"),
           E(TABLE, {"disks": 3, "missing": 1, "beyond": (1, 2, 3)}, HINT,
             "auf dem fehlenden Datenträger luns_grenze.s10"), gui_sample=True),
        _m("alle-luns-fehlen", "luns_grenze", L, combine(remove("s01"), remove("s10")),
           E(ARRANGE, {"disks": 3, "missing": 2, "beyond": (1, 2, 3, 4)}, ERROR, "fehlt")),
        _m("s01-zu-kurz", "luns_grenze", L, resize("s01", lambda s: 100 * BLOCK),
           E(TABLE, {"disks": 3, "missing": 0, "beyond": (4,)}, HINT, "reicht über"), gui_sample=True),
        _m("s01-leer", "luns_grenze", L, resize("s01", lambda s: 0),
           E(TABLE, {"disks": 3, "missing": 0, "beyond": (3, 4)}, HINT, "reicht über")),
        _m("s01-zu-lang", "luns_grenze", L, resize("s01", lambda s: s.file_size("s01") + 10 * BLOCK),
           E(ARRANGE, {"disks": 3, "missing": 0, "errors": 0, "hints": 0}, INFO, "nicht erreichbar")),
        _m("s01-kein-vielfaches", "luns_grenze", L, resize("s01", lambda s: s.file_size("s01") - 100),
           E(ARRANGE, {"disks": 3, "errors": 0}, HINT, "kein Vielfaches von 512")),
        _m("zusaetzliche-datei", "luns_grenze", L, add_file("s23", 8 * BLOCK),
           E(ARRANGE, {"disks": 4, "missing": 0, "errors": 0}, HINT, "nicht in der Laufwerkstabelle")),
    )


CATALOG: tuple[Mutation, ...] = _catalog()


def check_expected(name: str, log, sources, expected: Expected) -> None:
    """Check result, severity and keyword of a damage (FR-007, research R3)."""
    observed = observe(log, sources)
    differing = {key: (observed[key], value) for key, value in expected.outcome.items() if observed[key] != value}
    assert not differing, f"{name}: Ergebnis (beobachtet, erwartet) {differing}"

    step = next((item for item in log.steps if item.title == expected.step), None)
    assert step is not None, f"{name}: Schritt „{expected.step}“ fehlt im Log"
    assert expected.severity is not None and expected.keyword is not None, (
        f"{name}: Erwartung ohne Stufe oder Stichwort"
    )
    assert step.severity == expected.severity, (
        f"{name}: Schritt „{step.title}“ hat Stufe {step.severity}, erwartet {expected.severity}; "
        f"Ergebnis: {step.result}"
    )
    if expected.keyword in step.result:
        return
    matching = [entry for entry in step.entries if expected.keyword in entry.text]
    assert matching, (
        f"{name}: Stichwort „{expected.keyword}“ fehlt in Schritt „{step.title}“; Ergebnis: {step.result}; "
        f"Einträge: {[entry.text[:80] for entry in step.entries]}"
    )
    assert any(entry.severity == expected.severity for entry in matching), (
        f"{name}: Eintrag mit „{expected.keyword}“ hat Stufe {[e.severity for e in matching]}, "
        f"erwartet {expected.severity}"
    )
