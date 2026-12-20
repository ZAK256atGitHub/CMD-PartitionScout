"""Runs with CMD HD DOS and HD-Tools in the emulated C64 (Spec 021, research R5, R7, R8).

The tool always addresses the HD by its drive number 8, never by device 30
(a query there blocks the bus in VICE 3.9 in normal mode). In configuration
mode, HD-Tools and „add drive“ from the system disk use device 30
themselves; that works (Spec 024, research R1).
"""

from __future__ import annotations

import re
import time
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from tools.vice_testdata.config import Settings
from tools.vice_testdata.expected import C64Partition, parse_basic_listing
from tools.vice_testdata.scenario import ScenarioDrive, ScenarioPartition
from tools.vice_testdata.screen import Screen, ScreenTimeout
from tools.vice_testdata.session import TIMEOUT_FACTOR, WARP, ViceSession
from tools.vice_testdata.xdisplay import XServer

HD_DEVICE = 8
SYSTEM_DEVICE = 9
INSTALL_TIMEOUT = 300.0
MENU_TEXT = "PRESS A KEY (1-6) FOR SELECTION"
NOT_CONFIG_TEXT = "NOT SET FOR RE-CONFIGURATION"
# HD-Tools 1.12 calls TKSA with the secondary address $0F instead of $6F to read
# drive memory. The boot ROM of the HD then acknowledges it for only about 37 µs; if
# a VIC bad line falls on this moment, the KERNAL misses the acknowledgement, and C64
# and HD lock up on the serial bus. Because of this HD-Tools hung in about 1 % of
# the creations at "READING PARTITION TABLE" (docs/VICE_HAENGER_CMD_HD.md).
# start_hdtools therefore sets the byte in memory to $6F; tested with 762
# creations without a hang and with identical images.
HDTOOLS_TKSA_CODE = 0x5042
HDTOOLS_TKSA_ORIGINAL = bytes([0xA9, 0x0F, 0x20, 0x96, 0xFF])  # LDA #$0F / JSR TKSA
HDTOOLS_TKSA_PATCHED = bytes([0xA9, 0x6F, 0x20, 0x96, 0xFF])  # LDA #$6F / JSR TKSA
# If HD-Tools still stops while reading the table (e.g. during a long stall
# of the VM), nothing has been written yet; after HANG_TIMEOUT
# create_partition raises HangError, and the caller restarts VICE.
HANG_TIMEOUT = 60.0
# Waiting time for the other steps when creating; there writing may already happen.
CREATE_TIMEOUT = 300.0
# Waiting time after "Y" when deleting: HD-DOS moves the following partitions up with their data.
DELETE_TIMEOUT = 300.0
DELETE_QUESTION = "DELETE THIS PARTITION? (Y/N)"
DELETED_TEXT = "PARTITION DELETED."
NO_PARTITION_TEXT = "NO PARTITION AVAILABLE"
# In the delete dialog the name is padded with $A0; on the screen it appears as ".".
DELETE_NAME_FILL = "."
# Order of the types when pressing "+" in HD-Tools 1.12 (preliminary test)
TYPE_LABELS = {
    "native": "NATV",
    "1541": "1541",
    "1571": "1571",
    "1581": "1581",
    "1581cpm": "81-C",
    "printbuffer": "PBUF",
    "foreign": "FORN",
}
TYPE_ORDER = tuple(TYPE_LABELS)
NATIVE_STEP = 256
# Types with a size field after the type (Native: adjustable; the others: default)
SIZE_FIELD_TYPES = ("native", "printbuffer", "foreign")
# Line of a table entry. When creating, HD-Tools shows the number with three digits
# and leading zeros ("001") and the blocks with five digits; when deleting right-aligned
# with spaces ("  1", "  684"); there the name is padded with $A0, which looks
# like "." on the screen (trial run Spec 022, research R2).
_ENTRY_ROW = re.compile(r"^\s*\.(?=[ \d]{3}\.) *(\d{1,3})\.(.{16})\.(?=[ \d]{5}\.) *(\d{1,5})\.(.{4})\.")


class HdToolsError(Exception):
    def __init__(self, message: str, screen: Screen | None = None) -> None:
        text = f"{message}\n--- Bildschirm ---\n{screen.text}\n------------------" if screen else message
        super().__init__(text)
        self.screen = screen


class ConfigModeError(HdToolsError):
    pass


class HangError(HdToolsError):
    """HD-Tools hangs while reading the table; nothing has been written yet."""


@dataclass(frozen=True)
class EntryRow:
    number: int
    name: str
    blocks: int
    type_label: str


def _entry_row(screen: Screen) -> EntryRow | None:
    rows = [m for m in (_ENTRY_ROW.match(line) for line in screen.lines) if m]
    if not rows:
        return None
    match = rows[-1]
    return EntryRow(int(match.group(1)), match.group(2).strip(), int(match.group(3)), match.group(4))


def _load_program(session: ViceSession, name: str, device: int, timeout: float = 60.0) -> None:
    session.type("\x93")
    session.wait(lambda s: "READY." not in s, "leerer Bildschirm", 10)
    session.type(f'LOAD"{name}",{device}\r')
    screen = session.wait(lambda s: "READY." in s, f"Laden von {name}", timeout)
    if "?" in screen.text or "ERROR" in screen.text:
        raise HdToolsError(f"{name} lässt sich nicht laden", screen)


# --- Installation (create sys) ---------------------------------------------

_START_BLOCK_LINE = re.compile(r"SYSTEM STARTING BLOCK\s*=\s*(\d+)")


def _require_row(screen: Screen) -> EntryRow:
    """The input line; the caller has already waited for it."""
    row = _entry_row(screen)
    if row is None:
        raise HdToolsError("Eingabezeile von HD-Tools nicht gefunden", screen)
    return row


def _shown_start_block(screen: Screen) -> int | None:
    match = _START_BLOCK_LINE.search(screen.text)
    return int(match.group(1)) if match else None


_WRITE_ERROR = re.compile(r"WRITE ERROR\s*\d+")
_INSTALL_DONE = "PRESS RESET ON HD"


def _install_end(screen: Screen) -> bool:
    return _INSTALL_DONE in screen or _WRITE_ERROR.search(screen.text) is not None


def install_dos(
    session: ViceSession,
    start_block: int = 384,
    clear_below: bool = True,
    expect_error: str | None = None,
) -> Screen:
    """Install HD-DOS with ``create sys`` from the system disk (FR-011).

    ``create sys`` shows the start block and changes it with ``+``/``-`` in
    steps of 128 (Spec 023, research R1). Every key is typed on its own; the
    next one only follows when the new value is on the screen. With start
    block 0, ``create sys`` does not ask about clearing the area below.

    Spec 026: ``clear_below=False`` answers „CLEAR AREA BELOW SYSTEM?“ with
    ``N``. ``expect_error`` (e.g. ``"WRITE ERROR 4"``) expects ``rewrite dos``
    to abort instead of „PRESS RESET ON HD“ (research R3); any other end is
    a ``HdToolsError``.
    """
    session.wait_ready()
    _load_program(session, "CREATE SYS", SYSTEM_DEVICE)
    session.type_and_wait("RUN\r", "PRESS <RETURN>")
    screen = session.type_and_wait("\r", "RETURN TO ACCEPT")
    shown = _shown_start_block(screen)
    while shown != start_block:
        if shown is None:
            raise HdToolsError("create sys zeigt keinen Startblock", screen)
        previous = shown
        session.type("+" if start_block > shown else "-")
        # The predicate runs within this pass of the loop.
        screen = session.wait(lambda s: _shown_start_block(s) not in (None, previous),  # noqa: B023
                              f"Startblock nach {previous}", 10)
        shown = _shown_start_block(screen)
        if shown is None or (shown < previous) != (start_block < previous):
            # + wraps around to 0 behind the largest allowed value (research R1).
            raise HdToolsError(f"create sys nimmt Startblock {start_block} nicht an (Sprung von {previous} auf {shown})",
                               screen)
    if start_block:
        session.type_and_wait("\r", "CLEAR AREA BELOW SYSTEM?")
        session.type("Y" if clear_below else "N")
    else:
        session.type("\r")
    screen = session.wait(_install_end, "Ende von create sys", INSTALL_TIMEOUT)
    error = _WRITE_ERROR.search(screen.text)
    found = " ".join(error.group(0).split()) if error else None
    if expect_error is None and found:
        raise HdToolsError(f"create sys bricht mit {found} ab", screen)
    if expect_error is not None and found != expect_error:
        what = found or "Erfolg"
        raise HdToolsError(f"create sys endet mit {what} statt des erwarteten {expect_error}", screen)
    return screen


# --- Reading out ---------------------------------------------------------------

def drive_status(session: ViceSession, timeout: float = 30.0) -> str:
    """Status message of device 8 via channel 15, e.g. ``73,CMD HD DOS V1.92,00,00``.

    If the HD does not respond (Spec 026 research D7), a ``ScreenTimeout`` comes after ``timeout``.
    """
    session.wait_ready()
    session.type("\x93")
    session.wait(lambda s: "READY." not in s, "leerer Bildschirm", 10)
    session.type(f'NEW\r10 OPEN15,{HD_DEVICE},15:INPUT#15,A$,B$,C$,D$:PRINT"ST="A$","B$","C$","D$:CLOSE15\rRUN\r')
    session.wait(lambda s: any(line.startswith("ST=") for line in s.lines), "Laufwerksstatus", timeout)
    # The line is only complete once BASIC is back at READY.; PRINT may still be writing it before.
    screen = session.wait(lambda s: s.text.rstrip().endswith("READY."), "Ende der Statusabfrage", 30)
    line = next(line for line in screen.lines if line.startswith("ST="))
    a, b, c, d = (part.strip() for part in line[3:].split(",", 3))
    return f"{a}, {b}, {c}, {d}"


def read_partition_dir(session: ViceSession) -> tuple[C64Partition, ...]:
    """Load ``$=P`` and read the list from the C64 memory (FR-018, research R5)."""
    session.wait_ready()
    _load_program(session, "$=P", HD_DEVICE)
    pointers = session.memory(0x2B, 0x2E)
    start = pointers[0] | pointers[1] << 8
    end = pointers[2] | pointers[3] << 8
    ram = session.memory(start, end - 1)
    partitions = parse_basic_listing(ram, start)
    # Compare with the screen output of LIST (first lines)
    session.type("\x93LIST\r")
    screen = session.wait(lambda s: s.text.rstrip().endswith("READY."), "LIST", 60)
    shown = [line for line in screen.lines if re.match(r"^\d+\s+\"", line)]
    for line, partition in zip(shown[1:], partitions, strict=False):
        if not line.startswith(f"{partition.number} ") or f'"{partition.name}"' not in line:
            raise HdToolsError(f"LIST zeigt {line!r}, im Speicher steht {partition}", screen)
    return partitions


# --- HD-Tools ----------------------------------------------------------------

def enter_config_mode(session: ViceSession, xserver: XServer, settings: Settings, diag: Path) -> int:
    """Configuration mode by menu click, checked with HD-Tools (FR-012–FR-014).

    Return the number of repeated clicks (``click_config_mode``).
    """
    repeated = click_config_mode(session, xserver, settings, diag)
    start_hdtools(session)
    return repeated


# The click on the drive status sometimes does not open the menu (measured on
# 16.12.2026: 3 of 100 clicks; a second click helped every time). Whether the menu is
# open shows the entry below the second click point: bright in the menu, otherwise
# the blue C64 screen lies there.
MENU_CLICK_ATTEMPTS = 3
MENU_OPEN_WAIT = 2.0
MENU_OPEN_LIGHT = 0.5


def _wait_menu_open(session: ViceSession, xserver: XServer, settings: Settings) -> bool:
    deadline = time.monotonic() + MENU_OPEN_WAIT * TIMEOUT_FACTOR
    while True:
        if xserver.light_fraction(*settings.click_config_item) >= MENU_OPEN_LIGHT:
            return True
        if time.monotonic() > deadline:
            return False
        session.settle(0.1)


def _click_drive_menu(session: ViceSession, xserver: XServer, settings: Settings, diag: Path,
                      item: tuple[int, int], prefix: str) -> int:
    """Open the menu of the drive status (with repetition) and click ``item``."""
    session.wait_ready()
    session.settle(0.5)
    xserver.screenshot(diag / f"{prefix}-1-vorher.png")
    repeated = 0
    for attempt in range(MENU_CLICK_ATTEMPTS):
        xserver.click(*settings.click_drive_led)
        if _wait_menu_open(session, xserver, settings):
            break
        if attempt + 1 < MENU_CLICK_ATTEMPTS:
            repeated += 1
    xserver.screenshot(diag / f"{prefix}-2-menue.png")
    xserver.click(*item)
    session.settle(1.5)
    xserver.screenshot(diag / f"{prefix}-3-nachher.png")
    return repeated


def click_config_mode(session: ViceSession, xserver: XServer, settings: Settings, diag: Path) -> int:
    """Set the configuration mode by menu click without starting a program.

    If the click on the drive status does not open the menu, click again, at
    most ``MENU_CLICK_ATTEMPTS`` times; return the number of repeated clicks.
    Whether the configuration mode is set afterwards only shows in the next
    program (HD-Tools or „add drive“); the screenshots in the diagnosis
    folder help with the search.
    """
    return _click_drive_menu(session, xserver, settings, diag, settings.click_config_item, "config")


def click_install_mode(session: ViceSession, xserver: XServer, settings: Settings, diag: Path) -> int:
    """Set the installation mode („Reset drive #8 to Installation Mode“, Spec 026 research R1).

    Only in it does ``create sys`` address device 30; in normal operation it
    reports ``?DEVICE NOT PRESENT``. Whether the mode is set only shows in ``create sys``.
    """
    return _click_drive_menu(session, xserver, settings, diag, settings.click_install_item, "install")


def start_hdtools(session: ViceSession) -> None:
    """Load HD-Tools from the system disk and wait for the main menu."""
    _load_program(session, "HD-TOOLS.64", SYSTEM_DEVICE)
    session.type("RUN\r")
    screen = session.wait(lambda s: "PRESS ANY KEY" in s or NOT_CONFIG_TEXT in s, "Start von HD-Tools", 60)
    if NOT_CONFIG_TEXT in screen:
        raise ConfigModeError("HD-Tools: Konfigurationsmodus nicht angenommen", screen)
    session.type(" ")
    screen = session.wait(lambda s: MENU_TEXT in s or NOT_CONFIG_TEXT in s, "Hauptmenü von HD-Tools", 60)
    if NOT_CONFIG_TEXT in screen:
        raise ConfigModeError(
            "Konfigurationsmodus nicht angenommen; Klickpunkte [click] in der Einstellungsdatei prüfen "
            "(Bildschirmfotos config-*.png im Diagnoseordner)",
            screen,
        )
    patch_hdtools(session)


def patch_hdtools(session: ViceSession) -> None:
    """Set the secondary address for TKSA in HD-Tools from $0F to $6F (see HDTOOLS_TKSA_CODE)."""
    monitor = session.active_monitor
    end = HDTOOLS_TKSA_CODE + len(HDTOOLS_TKSA_ORIGINAL) - 1
    try:
        code = monitor.mem_get(HDTOOLS_TKSA_CODE, end)
        if code == HDTOOLS_TKSA_ORIGINAL:
            monitor.mem_set(HDTOOLS_TKSA_CODE + 1, HDTOOLS_TKSA_PATCHED[1:2])
            code = monitor.mem_get(HDTOOLS_TKSA_CODE, end)
    finally:
        monitor.resume()
    if code != HDTOOLS_TKSA_PATCHED:
        raise HdToolsError(
            f"HD-Tools lässt sich nicht patchen: bei ${HDTOOLS_TKSA_CODE:04X} steht {code.hex(' ')}, "
            f"erwartet {HDTOOLS_TKSA_ORIGINAL.hex(' ')} (andere Version von HD-Tools?)"
        )


def _row(session: ViceSession, what: str, check=lambda row: True, timeout: float = 30.0) -> EntryRow:
    screen = session.wait(lambda s: (r := _entry_row(s)) is not None and check(r), what, timeout)
    return _require_row(screen)


def _steps(current: int, target: int, step: int) -> str:
    if target >= current:
        return "+" * ((target - current) // step)
    return "-" * ((current - target) // step)


def _number_steps(current: int, target: int, used: set[int]) -> str:
    """HD-Tools skips used numbers when paging."""
    if target >= current:
        return "+" * sum(1 for n in range(current + 1, target + 1) if n not in used)
    return "-" * sum(1 for n in range(target, current) if n not in used)


def _used_steps(current: int, target: int, used: set[int]) -> str:
    """In the delete dialog HD-Tools skips the free numbers when paging."""
    if target >= current:
        return "+" * sum(1 for n in range(current + 1, target + 1) if n in used)
    return "-" * sum(1 for n in range(target, current) if n in used)


FIELD_SETTLE = 1.0


def _press_until(session: ViceSession, field: str, wanted, key: str, limit: int = 300) -> None:
    """Press ``key`` one at a time until the field shows ``wanted`` (only without warp).

    In real time HD-Tools pages differently than in warp mode (used numbers
    are not skipped), so the tool does not count ahead here but reads the
    screen after every key press.
    """
    for _ in range(limit):
        current = getattr(_entry_row(session.screen()), field)
        if current == wanted:
            return
        session.type(key)
        session.wait(lambda s: (r := _entry_row(s)) is not None and getattr(r, field) != current,  # noqa: B023
                     f"Änderung im Feld {field}", 30)
    raise HdToolsError(f"Feld {field} erreicht {wanted!r} nicht nach {limit} Tastendrücken", session.screen())


def _field_return(session: ViceSession) -> None:
    session.type("\r")
    session.settle(FIELD_SETTLE)


def create_partition(
    session: ViceSession, partition: ScenarioPartition, used: Iterable[int] = frozenset()
) -> dict[str, float]:
    """Create a partition with HD-Tools (menu item 4, research R8, R13).

    The input (number, type, size if any, name) is typed in one go; before
    writing, the tool checks the line on the screen and answers "N" if it
    differs. Return the duration of the phases (reading the table, input,
    writing), for debugging the hangs.
    """
    phases: dict[str, float] = {}
    mark = time.monotonic()
    session.type("4")
    # HD-Tools shows the main menu also without configuration mode; the message
    # only appears after choosing "Create". This is the actual success check
    # for the mouse click (FR-014).
    try:
        screen = session.wait(
            lambda s: NOT_CONFIG_TEXT in s or _entry_row(s) is not None, "Eingabefeld Nummer", HANG_TIMEOUT
        )
    except ScreenTimeout as error:
        raise HangError(
            f"HD-Tools hängt seit {HANG_TIMEOUT * TIMEOUT_FACTOR:.0f} s beim Lesen der Tabelle (Partition {partition.number})"
        ) from error
    if NOT_CONFIG_TEXT in screen:
        raise ConfigModeError(
            "Konfigurationsmodus nicht angenommen; Klickpunkte [click] in der Einstellungsdatei prüfen "
            "(Bildschirmfotos config-*.png im Diagnoseordner)",
            screen,
        )
    row = _require_row(screen)
    phases["lesen"] = time.monotonic() - mark
    mark = time.monotonic()
    number_keys = _number_steps(row.number, partition.number, set(used))
    type_keys = "+" * TYPE_ORDER.index(partition.type)
    # Native partitions always carry a size; the scenario check enforces it.
    native_blocks = partition.blocks if partition.type == "native" else None
    if partition.type == "native" and native_blocks is None:
        raise HdToolsError(f"Native-Partition {partition.number} ohne Größe")
    size_keys = None
    if partition.type in SIZE_FIELD_TYPES:
        size_keys = _steps(row.blocks, native_blocks, NATIVE_STEP) if native_blocks is not None else ""
    if WARP:
        keys = number_keys + "\r" + type_keys + "\r"
        if size_keys is not None:
            keys += size_keys + "\r"
        session.type(keys + partition.name + "\r")
    else:
        # In real time HD-Tools loses keys from the bundled buffer; send every key
        # on its own and wait for the change on the screen.
        _press_until(session, "number", partition.number, "+" if partition.number > row.number else "-")
        _field_return(session)
        _press_until(session, "type_label", TYPE_LABELS[partition.type], "+")
        _field_return(session)
        if size_keys is not None:
            if native_blocks is not None:
                _press_until(session, "blocks", native_blocks, "+" if native_blocks > row.blocks else "-")
            _field_return(session)
        session.type(partition.name)
        session.settle(FIELD_SETTLE)
        session.type("\r")

    screen = session.wait_text("WRITE NEW TABLE TO HD (Y/N)?", CREATE_TIMEOUT)
    phases["eingeben"] = time.monotonic() - mark
    mark = time.monotonic()
    final = _entry_row(screen)
    wanted_blocks = partition.blocks if partition.type == "native" else None
    if (
        final is None
        or final.number != partition.number
        or final.name != partition.name
        or final.type_label != TYPE_LABELS[partition.type]
        or (wanted_blocks is not None and final.blocks != wanted_blocks)
    ):
        session.type("N")
        raise HdToolsError(
            f"HD-Tools zeigt {final} statt Nummer {partition.number}, Name {partition.name!r}, "
            f"Typ {TYPE_LABELS[partition.type]}, Blöcke {wanted_blocks}; Tabelle nicht geschrieben",
            screen,
        )
    session.type("Y")
    session.wait_text("PRESS ANY KEY TO CONTINUE", CREATE_TIMEOUT)
    session.type(" ")
    session.wait_text(MENU_TEXT, CREATE_TIMEOUT)
    phases["schreiben"] = time.monotonic() - mark
    return phases


def delete_partition(
    session: ViceSession, number: int, name: str, used: Iterable[int] = frozenset()
) -> dict[str, float]:
    """Delete a partition with HD-Tools (menu item 5, Spec 022 research R2).

    HD-Tools preselects the smallest used number; ``+``/``-`` jump to the
    next or previous used number. Before "Y" the tool checks number and name
    in the line of the question and answers "N" if they differ. HD-DOS then
    moves the following partitions up; the entry stays as a remnant with
    type 00. Return the duration of the phases.
    """
    phases: dict[str, float] = {}
    mark = time.monotonic()
    session.type("5")
    try:
        screen = session.wait(
            lambda s: NOT_CONFIG_TEXT in s or NO_PARTITION_TEXT in s or _entry_row(s) is not None,
            "Auswahl der Partition", HANG_TIMEOUT,
        )
    except ScreenTimeout as error:
        raise HangError(
            f"HD-Tools hängt seit {HANG_TIMEOUT * TIMEOUT_FACTOR:.0f} s beim Lesen der Tabelle (Partition {number})"
        ) from error
    if NOT_CONFIG_TEXT in screen:
        raise ConfigModeError("Konfigurationsmodus nicht angenommen", screen)
    if NO_PARTITION_TEXT in screen:
        raise HdToolsError(f"HD-Tools bietet keine Partition zum Löschen an (Partition {number})", screen)
    row = _require_row(screen)
    phases["lesen"] = time.monotonic() - mark
    mark = time.monotonic()
    if WARP:
        keys = _used_steps(row.number, number, set(used))
        if keys:
            session.type(keys)
        session.wait(lambda s: (r := _entry_row(s)) is not None and r.number == number,
                     f"Auswahl von Partition {number}", 30)
    else:
        _press_until(session, "number", number, "+" if number > row.number else "-")
    session.settle(FIELD_SETTLE)
    session.type("\r")
    screen = session.wait_text(DELETE_QUESTION, 30)
    phases["auswählen"] = time.monotonic() - mark
    mark = time.monotonic()
    shown = _entry_row(screen)
    if shown is None or shown.number != number or shown.name != name.ljust(16, DELETE_NAME_FILL):
        session.type("N")
        raise HdToolsError(
            f"HD-Tools zeigt {shown} statt Nummer {number}, Name {name!r}; nichts gelöscht", screen
        )
    session.type("Y")
    session.wait_text(DELETED_TEXT, DELETE_TIMEOUT)
    session.type(" ")
    session.wait_text(MENU_TEXT, DELETE_TIMEOUT)
    phases["löschen"] = time.monotonic() - mark
    return phases


# --- Adding drives with „add drive“ (Spec 024) ---------------------------------

ADD_DRIVE_PROGRAM = "ADD DRIVE"
ADD_DRIVE_INTRO = "PRESS RETURN TO CONTINUE"
ADD_DRIVE_ASK = "ADD OR REMOVE DRIVE (A/R)?"
ADD_DRIVE_CONFIRM = "ADD DRIVE TO SYSTEM (Y/N)?"
ADD_DRIVE_WRITTEN = "WRITING HARDWARE BLOCK"
ADD_DRIVE_TABLE_HEAD = "DEV LUN   DEV LUN   DEV LUN   DEV LUN"
# Messages with which „add drive“ ends without an entry (listing v2.00)
ADD_DRIVE_ERRORS = ("HD NOT PRESENT", "NO NEW DRIVES FOUND", "NO ROOM IN DRIVE TABLE", "SCSI ERROR",
                    "INCORRECT BLOCK SIZE", "DISK ERROR", "CANNOT BE REMOVED")
# Waiting times: start and questions are quick; the search queries up to 64 ID/LUN,
# writing the „hardware block“ goes over the serial bus (preliminary test: about 1 s).
ADD_DRIVE_TIMEOUT = 60.0
ADD_DRIVE_SCAN_TIMEOUT = 180.0
# After RETURN „add drive“ addresses device 30. If the click did not set the
# configuration mode, it ends at once with „?DEVICE NOT PRESENT“ (hang in viele_luns,
# 16.12.2026); otherwise the question A/R comes in under 1 s. The waiting time stays
# as a safeguard. In both cases the caller restarts VICE.
ADD_DRIVE_ASK_TIMEOUT = 20.0
ADD_DRIVE_NO_DEVICE = "?DEVICE NOT PRESENT"
ADD_DRIVE_TABLE_ROWS = 14
ADD_DRIVE_TABLE_COLUMNS = 4
ADD_DRIVE_COLUMN_WIDTH = 10
_DRIVE_FOUND = re.compile(r"DRIVE FOUND:\s*([\d.]+)\s*MB\s+(\d)\s+(\d)")


def add_drive_size_text(size_bytes: int) -> str:
    """Size as „add drive“ shows it: (last block · 512) / 10⁶, rounded to two places."""
    hundredths = ((size_bytes // 512 - 1) * 512 + 5000) // 10000
    return repr(hundredths / 100).removesuffix(".0")


def _table_cells(screen: Screen) -> list[list[str]]:
    """The 56 cells of the table „CURRENTLY RECOGNIZED SCSI DRIVES“ in slot order, each as a word list."""
    head = next((row for row, line in enumerate(screen.lines) if ADD_DRIVE_TABLE_HEAD in line), None)
    if head is None or len(screen.lines) < head + 2 + ADD_DRIVE_TABLE_ROWS:
        raise HdToolsError("add drive zeigt keine Tabelle der Laufwerke", screen)
    rows = screen.lines[head + 2:head + 2 + ADD_DRIVE_TABLE_ROWS]
    cells = []
    for column in range(ADD_DRIVE_TABLE_COLUMNS):
        start = column * ADD_DRIVE_COLUMN_WIDTH
        cells += [row[start:start + ADD_DRIVE_COLUMN_WIDTH].split() for row in rows]
    return cells


def cursor_slot(screen: Screen) -> int | None:
    """Slot behind which the cursor mark stands when removing (Spec 027, research R2)."""
    return next((index for index, cell in enumerate(_table_cells(screen)) if REMOVE_CURSOR_MARK in cell), None)


def parse_drive_table(screen: Screen) -> tuple[tuple[int, int], ...]:
    """Read the table „CURRENTLY RECOGNIZED SCSI DRIVES“ of „add drive“ (Spec 024, data-model.md).

    Four columns of 14 slots, filled column by column; every column uses ten
    characters with ID and LUN, a free slot shows ``-   -``. The used slots
    stand without a gap at the start, as in the drive map of the HD. The
    cursor mark that stays behind a slot when removing is skipped
    (Spec 027, research R2).
    """
    cells = [[part for part in cell if part != REMOVE_CURSOR_MARK] for cell in _table_cells(screen)]
    drives: list[tuple[int, int]] = []
    for index, cell in enumerate(cells):
        if cell == ["-", "-"]:
            continue
        if len(cell) != 2 or not all(part.isdigit() for part in cell) or len(drives) != index:
            raise HdToolsError(f"Platz {index} der Laufwerkstabelle nicht lesbar: {cell}", screen)
        drives.append((int(cell[0]), int(cell[1])))
    return tuple(drives)


def _add_drive_error(screen: Screen) -> str | None:
    return next((text for text in ADD_DRIVE_ERRORS if text in screen), None)


def add_drive(session: ViceSession, drive: ScenarioDrive) -> tuple[tuple[int, int], ...]:
    """Add ``drive`` with „add drive“ v2.00 from the system disk (Spec 024, research R1).

    The configuration mode must be set (``click_config_mode``). „add drive“
    takes the first drive that is not in the table yet; before "Y" the tool
    checks ID, LUN and size and answers "N" if they differ. Return the table
    shown afterwards in table order.
    """
    _load_program(session, ADD_DRIVE_PROGRAM, SYSTEM_DEVICE)
    session.type("RUN\r")
    session.wait(lambda s: ADD_DRIVE_INTRO in s, "Hinweis von add drive", ADD_DRIVE_TIMEOUT)
    session.type("\r")
    screen = session.wait(lambda s: ADD_DRIVE_ASK in s or ADD_DRIVE_NO_DEVICE in s or _add_drive_error(s) is not None,
                          "Frage add/remove", ADD_DRIVE_ASK_TIMEOUT)
    if ADD_DRIVE_NO_DEVICE in screen:
        raise ConfigModeError("add drive: Gerät 30 antwortet nicht, Konfigurationsmodus nicht gesetzt", screen)
    if ADD_DRIVE_ASK not in screen:
        raise HdToolsError(f"add drive: {_add_drive_error(screen)}", screen)
    session.type("A\r")
    screen = session.wait(lambda s: ADD_DRIVE_CONFIRM in s or _add_drive_error(s) is not None,
                          "Suche nach dem neuen Laufwerk", ADD_DRIVE_SCAN_TIMEOUT)
    if ADD_DRIVE_CONFIRM not in screen:
        raise HdToolsError(f"add drive: {_add_drive_error(screen)} (erwartet ID {drive.scsi_id}/LUN {drive.lun})",
                           screen)
    match = _DRIVE_FOUND.search(screen.text)
    wanted_size = add_drive_size_text(drive.size_bytes)
    problem = None
    if match is None:
        problem = "Zeile DRIVE FOUND nicht lesbar"
    elif (int(match.group(2)), int(match.group(3))) != (drive.scsi_id, drive.lun):
        problem = f"ID {match.group(2)}/LUN {match.group(3)} statt ID {drive.scsi_id}/LUN {drive.lun}"
    elif match.group(1) != wanted_size:
        problem = f"{match.group(1)} MB statt {wanted_size} MB für ID {drive.scsi_id}/LUN {drive.lun}"
    if problem:
        session.type("N\r")
        raise HdToolsError(f"add drive findet {problem}; nichts eingetragen", screen)
    session.type("Y\r")
    screen = session.wait(lambda s: "READY." in s, "Ende von add drive", ADD_DRIVE_SCAN_TIMEOUT)
    if ADD_DRIVE_WRITTEN not in screen:
        raise HdToolsError(f"add drive: {_add_drive_error(screen) or 'Tabelle nicht geschrieben'}", screen)
    return parse_drive_table(screen)


# --- Removing a drive with „add drive“ (Spec 027) ------------------------------

REMOVE_WARNING_ASK = "CONTINUE (Y/N)?"
REMOVE_SELECT = "TO REMOVE - PRESS RETURN TO CONTINUE"
REMOVE_CONFIRM = "ARE YOU SURE (Y/N)?"
REMOVE_DONE = "DRIVE HAS BEEN REMOVED."
REMOVE_SYSTEM_DRIVE = "SORRY... THE SYSTEM DRIVE"
# The underscore with which „add drive“ marks the chosen slot comes from the
# screen decoder as "<" (preliminary test, research R2).
REMOVE_CURSOR_MARK = "<"
REMOVE_CURSOR_WAIT = 10.0
_REMOVE_ASK = re.compile(r"REMOVE DEV\.\s*(\d)\s+LUN\.\s*(\d)")


def remove_drive(session: ViceSession, drive: tuple[int, int], slot: int) -> tuple[tuple[int, int], ...]:
    """Remove ``drive`` (ID, LUN) at slot ``slot`` with „add drive“ v2.00 (Spec 027, research R1, D3).

    The configuration mode must be set (``click_config_mode``). The tool
    moves the cursor down with CRSR to ``slot`` and checks the question
    „REMOVE DEV. d LUN. l“ before "Y"; if it differs, it answers "N".
    Return the table shown afterwards in table order.
    """
    if slot < 1:
        raise ValueError("Platz 0 ist das Systemlaufwerk, add drive entfernt es nicht")
    _load_program(session, ADD_DRIVE_PROGRAM, SYSTEM_DEVICE)
    session.type("RUN\r")
    session.wait(lambda s: ADD_DRIVE_INTRO in s, "Hinweis von add drive", ADD_DRIVE_TIMEOUT)
    session.type("\r")
    screen = session.wait(lambda s: ADD_DRIVE_ASK in s or ADD_DRIVE_NO_DEVICE in s or _add_drive_error(s) is not None,
                          "Frage add/remove", ADD_DRIVE_ASK_TIMEOUT)
    if ADD_DRIVE_NO_DEVICE in screen:
        raise ConfigModeError("add drive: Gerät 30 antwortet nicht, Konfigurationsmodus nicht gesetzt", screen)
    if ADD_DRIVE_ASK not in screen:
        raise HdToolsError(f"add drive: {_add_drive_error(screen)}", screen)
    session.type("R\r")
    screen = session.wait(lambda s: REMOVE_WARNING_ASK in s or _add_drive_error(s) is not None,
                          "Warnung vor dem Entfernen", ADD_DRIVE_SCAN_TIMEOUT)
    if REMOVE_WARNING_ASK not in screen:
        raise HdToolsError(f"add drive: {_add_drive_error(screen)}", screen)
    session.type("Y\r")
    screen = session.wait(lambda s: REMOVE_SELECT in s, "Auswahl des Laufwerks", ADD_DRIVE_TIMEOUT)
    # Every key on its own: GET reads them one after the other, the keyboard buffer of the C64 holds only 10.
    current = cursor_slot(screen) or 0
    while current < slot:
        session.type("\x11")
        try:
            screen = session.wait(lambda s: (cursor_slot(s) or 0) > current, "Cursor bewegt", REMOVE_CURSOR_WAIT)  # noqa: B023
        except ScreenTimeout:
            raise HdToolsError(f"add drive: Cursor bleibt auf Platz {current}, Platz {slot} nicht erreicht",
                               session.screen()) from None
        current = cursor_slot(screen) or 0
    if current != slot:
        raise HdToolsError(f"add drive: Cursor auf Platz {current} statt {slot}", screen)
    session.type("\r")
    screen = session.wait(lambda s: REMOVE_CONFIRM in s or REMOVE_SYSTEM_DRIVE in s,
                          "Rückfrage zum Entfernen", ADD_DRIVE_TIMEOUT)
    match = _REMOVE_ASK.search(screen.text)
    shown = (int(match.group(1)), int(match.group(2))) if match else None
    if REMOVE_SYSTEM_DRIVE in screen or shown != tuple(drive):
        if REMOVE_CONFIRM in screen:
            session.type("N")
        what = "das Systemlaufwerk" if shown is None else f"ID {shown[0]}/LUN {shown[1]}"
        raise HdToolsError(f"add drive will {what} entfernen statt ID {drive[0]}/LUN {drive[1]}; nichts entfernt",
                           screen)
    session.type("Y")
    screen = session.wait(lambda s: "READY." in s, "Ende von add drive", ADD_DRIVE_SCAN_TIMEOUT)
    if REMOVE_DONE not in screen:
        raise HdToolsError(f"add drive: {_add_drive_error(screen) or 'Laufwerk nicht entfernt'}", screen)
    return parse_drive_table(screen)


def leave_hdtools(session: ViceSession) -> None:
    """Menu item 6; HD-Tools then asks for a reset of the HD."""
    session.type("6")
    session.wait_text("PRESS ANY KEY", 60)
    session.type(" ")
    session.wait_ready(60)

