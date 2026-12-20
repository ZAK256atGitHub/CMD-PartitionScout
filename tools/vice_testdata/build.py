"""Run per scenario: install, carry out steps, read out, scrub, store (Spec 021, 022).

States (data-model.md „Build-Ablauf“): checked → installed → (drives
added, Spec 024) → created → read out → scrubbed → compared → stored. ``test_data/real/`` only
changes in the last step (FR-025); raw images stay in the work folder (FR-024).
"""

from __future__ import annotations

import contextlib
import datetime
import functools
import hashlib
import os
import shutil
import time
import traceback
from dataclasses import dataclass, replace
from pathlib import Path
from collections.abc import Callable, Iterator, Sequence
from typing import TypeVar

from cmd_partitionscout.disk_set import find_lun_files
from tools.vice_testdata import hdtools
from tools.vice_testdata.config import Settings
from tools.vice_testdata.evaluate import evaluate
from tools.vice_testdata.expected import (
    NO_RESPONSE,
    C64Partition,
    build_expected,
    drive_order_deviation,
    missing_or_extra,
)
from tools.vice_testdata.manifest import (
    MANIFEST_NAME,
    LunFileEntry,
    Manifest,
    ManifestEntry,
    describe_ranges,
    diff_ranges,
    pack_xz,
    pack_zeros_xz,
    stable_json_text,
    unpack_xz,
    verify_entry,
    write_bytes_atomic,
)
from tools.vice_testdata.scenario import (
    COMPOSE,
    DELETE,
    MAX_LUN,
    MAX_SCSI_ID,
    Scenario,
    ScenarioDrive,
    ScenarioInstall,
    ScenarioStep,
)
from tools.vice_testdata.screen import ScreenTimeout
from tools.vice_testdata.scrub import scrub_generated
from tools.vice_testdata.session import ViceSession
from tools.vice_testdata.xdisplay import XServer

OK, UNCHANGED, FAILED = "OK", "UNVERÄNDERT", "FEHLER"
# Maximum number of VICE restarts per scenario because of a hanging HD-Tools (hdtools.HangError).
# Since the patch in hdtools.patch_hdtools, HD-Tools no longer hangs by itself; the
# restart only catches rare cases, such as a long stall of the VM.
MAX_HANG_RESTARTS = 5
# Drive map of the HD relative to X·512 (Spec 024, research R1)
DRIVE_TABLE_OFFSET = 0x500
DRIVE_TABLE_SLOTS = 56
# Spec 026 (research D7): waiting time for the drive status after an aborted reinstallation
NO_RESPONSE_TIMEOUT = 10.0

T = TypeVar("T")


class BuildError(Exception):
    pass


@dataclass
class BuildResult:
    scenario: str
    status: str
    message: str = ""
    diag: Path | None = None
    warnings: tuple[str, ...] = ()


class _Steps:
    """Print one line with the duration per step."""

    def __init__(self, out: Callable[[str], None], name: str) -> None:
        self.out, self.name = out, name

    def run(self, title: str, action: Callable[[], T]) -> T:
        started = time.monotonic()
        result = action()
        self.out(f"  {self.name}: {title} ({duration_text(time.monotonic() - started)})")
        return result


def duration_text(seconds: float) -> str:
    """``12.8 s`` or, from one minute on, ``11 min 40 s`` (contracts/files.md, progress)."""
    if seconds < 60:
        return f"{seconds:.1f} s"
    minutes, rest = divmod(round(seconds), 60)
    return f"{minutes} min {rest} s"


def size_text(size_bytes: int) -> str:
    for unit, factor in (("MiB", 1 << 20), ("KiB", 1 << 10)):
        if size_bytes % factor == 0:
            return f"{size_bytes // factor} {unit}"
    return f"{size_bytes} B"


def lun_path(raw: Path, drive: ScenarioDrive) -> Path:
    """LUN file next to the DHD file, as VICE looks for it: ``<name>.s<ID><LUN>``."""
    return raw.with_name(f"{raw.stem}.{drive.file_suffix}")


def remove_lun_files(raw: Path) -> None:
    """Remove old LUN files next to ``raw``; otherwise VICE would attach them."""
    for scsi_id in range(MAX_SCSI_ID + 1):
        for lun in range(MAX_LUN + 1):
            for letter in "sS":
                raw.with_name(f"{raw.stem}.{letter}{scsi_id}{lun}").unlink(missing_ok=True)


def compose_images(lower: Path, upper: Path, start_block: int, target: Path) -> None:
    """Compose an image from two installations (Spec 026, research D2, R4).

    Below ``start_block`` (start block of the upper installation) the bytes
    come from ``lower``, from there on from ``upper``. Before that it is checked
    that every partition of the lower installation ends below the upper start
    block. ``target`` may be ``lower`` or ``upper``.
    """
    for number, name, _type, start, size, _beyond in evaluate(lower).partitions:
        if start + size > start_block:
            raise BuildError(f"Partition {number} {name!r} der unteren Installation endet bei Block "
                             f"{start + size}, über dem Startblock {start_block} der oberen; nichts abgelegt")
    lower_data, upper_data = Path(lower).read_bytes(), Path(upper).read_bytes()
    if len(lower_data) != len(upper_data):
        raise BuildError(f"Die Abbilder der Installationen sind verschieden groß "
                         f"({len(lower_data)} und {len(upper_data)} Byte)")
    cut = start_block * 512
    write_bytes_atomic(Path(target), lower_data[:cut] + upper_data[cut:])


def drive_table_in_file(raw: Path, x_blocks: int) -> tuple[tuple[int, int], ...]:
    """ID/LUN of the drive map up to the end marker, read directly from the file.

    Only for the restart after a hang in „add drive“: if the drive is already
    in the table, the pass was completed.
    """
    with raw.open("rb") as handle:
        handle.seek(x_blocks * 512 + DRIVE_TABLE_OFFSET)
        slots = handle.read(DRIVE_TABLE_SLOTS)
    drives = []
    for value in slots:
        if value == 0xFF:
            break
        drives.append((value >> 4, value & 0x0F))
    return tuple(drives)


def add_drives(
    scenario: Scenario,
    raw: Path,
    side: Path,
    open_config: Callable[[], contextlib.AbstractContextManager[ViceSession]],
    out: Callable[[str], None] = print,
    on_hang: Callable[[ViceSession, Exception, int], None] = lambda session, error, number: None,
    start: int = 0,
    stop: int | None = None,
) -> tuple[tuple[tuple[int, int], ...], int]:
    """Add the drives with ``in_table`` one after the other with „add drive“ (Spec 024, research R1, R2).

    Before every pass exactly the LUN file of the next drive is moved from
    ``side`` next to the DHD file; so „add drive“ finds only this drive, and
    the order of the table follows the scenario file. ``open_config`` starts
    VICE in configuration mode. If a pass hangs or the HD does not accept the
    configuration mode (``ConfigModeError``), it calls ``on_hang`` with the
    still running session (for the diagnosis) and restarts VICE, at most
    ``MAX_HANG_RESTARTS`` times per drive; if the drive is then already in the
    table, the pass counts as done (no drive twice). Return the table shown
    last and the number of all restarts.

    ``start``/``stop`` select a part of the drives with ``in_table``
    (``drives_before_steps``). The files with ``in_table = false`` are only
    added when the part reaches the last drive.
    """
    pending = list(scenario.table_drives)
    stop = len(pending) if stop is None else stop
    table: tuple[tuple[int, int], ...] = ((0, 0),) + tuple((d.scsi_id, d.lun) for d in pending[:start])
    restarts = 0
    for index, drive in enumerate(pending[start:stop], start + 1):
        os.replace(side / lun_path(raw, drive).name, lun_path(raw, drive))
        started = time.monotonic()
        attempts = 0
        while True:
            try:
                with open_config() as running:
                    try:
                        table = hdtools.add_drive(running, drive)
                    except (ScreenTimeout, hdtools.ConfigModeError) as error:
                        on_hang(running, error, restarts + 1)
                        raise
                break
            except (ScreenTimeout, hdtools.ConfigModeError) as error:
                attempts += 1
                restarts += 1
                if attempts > MAX_HANG_RESTARTS:
                    raise
                in_file = drive_table_in_file(raw, scenario.install_start_block)
                what = (f"add drive hängt bei {error.what!r}" if isinstance(error, ScreenTimeout)
                        else "Konfigurationsmodus nicht gesetzt")
                if (drive.scsi_id, drive.lun) in in_file:
                    out(f"    {what}, Laufwerk steht aber schon in der Tabelle ({attempts}/{MAX_HANG_RESTARTS})")
                    table = in_file
                    break
                out(f"    {what}; VICE wird neu gestartet ({attempts}/{MAX_HANG_RESTARTS})")
        wanted = ((0, 0),) + tuple((d.scsi_id, d.lun) for d in pending[:index])
        if table != wanted:
            raise BuildError(f"Laufwerkstabelle nach dem Eintragen von ID {drive.scsi_id}/LUN {drive.lun}: "
                             f"{list(table)} statt {list(wanted)}; nichts abgelegt")
        out(f"    Laufwerk ID {drive.scsi_id}/LUN {drive.lun} ({size_text(drive.size_bytes)}) eingetragen "
            f"[{index}/{len(pending)}] ({time.monotonic() - started:.1f} s)")
    if stop == len(pending):
        for drive in scenario.drives:
            if not drive.in_table:
                os.replace(side / lun_path(raw, drive).name, lun_path(raw, drive))
    return table, restarts


def remove_drives(
    scenario: Scenario,
    raw: Path,
    open_config: Callable[[], contextlib.AbstractContextManager[ViceSession]],
    out: Callable[[str], None] = print,
    on_hang: Callable[[ViceSession, Exception, int], None] = lambda session, error, number: None,
) -> tuple[tuple[tuple[int, int], ...], int]:
    """Remove the drives from ``[[remove_drive]]`` one after the other with „add drive“ (Spec 027, research D3).

    One pass per drive with a fresh VICE in configuration mode. The slot
    follows from the table expected after the previous passes. Hangs and a
    configuration mode that was not set are handled as in ``add_drives``; if
    the drive is already missing from the table in the file after a hang, the
    pass counts as done, and the table then comes from the file instead of the
    screen. The file of the drive stays. Return the table read last and the
    number of all restarts.
    """
    current = [(0, 0)] + [(d.scsi_id, d.lun) for d in scenario.table_drives]
    table: tuple[tuple[int, int], ...] = tuple(current)
    restarts = 0
    total = len(scenario.removed_drives)
    for index, removal in enumerate(scenario.removed_drives, 1):
        key = (removal.scsi_id, removal.lun)
        slot = current.index(key)
        started = time.monotonic()
        attempts = 0
        while True:
            try:
                with open_config() as running:
                    try:
                        table = hdtools.remove_drive(running, key, slot)
                    except (ScreenTimeout, hdtools.ConfigModeError) as error:
                        on_hang(running, error, restarts + 1)
                        raise
                break
            except (ScreenTimeout, hdtools.ConfigModeError) as error:
                attempts += 1
                restarts += 1
                if attempts > MAX_HANG_RESTARTS:
                    raise
                in_file = drive_table_in_file(raw, scenario.install_start_block)
                what = (f"add drive hängt bei {error.what!r}" if isinstance(error, ScreenTimeout)
                        else "Konfigurationsmodus nicht gesetzt")
                if key not in in_file:
                    out(f"    {what}, Laufwerk fehlt aber schon in der Tabelle; "
                        f"Laufwerkstabelle aus der Datei gelesen ({attempts}/{MAX_HANG_RESTARTS})")
                    table = in_file
                    break
                out(f"    {what}; VICE wird neu gestartet ({attempts}/{MAX_HANG_RESTARTS})")
        current.remove(key)
        if table != tuple(current):
            raise BuildError(f"Laufwerkstabelle nach dem Entfernen von ID {key[0]}/LUN {key[1]}: "
                             f"{list(table)} statt {current}; nichts abgelegt")
        out(f"    Laufwerk ID {key[0]}/LUN {key[1]} entfernt [{index}/{total}] "
            f"({time.monotonic() - started:.1f} s)")
    return table, restarts


def _save_diagnosis(xserver: XServer, session: ViceSession | None, diag: Path, error: BaseException) -> None:
    diag.mkdir(parents=True, exist_ok=True)
    text = getattr(error, "text", None) or getattr(getattr(error, "screen", None), "text", None)
    if text is None and session is not None and session.monitor is not None:
        try:
            text = session.screen().text
        except Exception:  # noqa: BLE001 - the diagnosis must not fail
            text = None
    (diag / "fehler.txt").write_text(
        "".join(traceback.format_exception(type(error), error, error.__traceback__))
        + ("\n--- Bildschirm ---\n" + text if text else ""),
        encoding="utf-8",
    )
    # The diagnosis must not fail itself.
    with contextlib.suppress(Exception):
        xserver.screenshot(diag / "fehler.png")


def run_steps(
    scenario_steps: Sequence[ScenarioStep],
    open_hdtools: Callable[[], contextlib.AbstractContextManager[ViceSession]],
    out: Callable[[str], None] = print,
) -> int:
    """Carry out the steps with HD-Tools; return the number of VICE restarts.

    ``open_hdtools`` starts VICE, sets the configuration mode and returns the
    session with HD-Tools running. ``pending`` and ``used`` only change when a
    step is completely done. A ``HangError`` only comes while HD-Tools reads
    the table, i.e. before anything was changed: then it continues with a
    fresh VICE at the same step (Spec 022 FR-006, R3).
    """
    used: set[int] = {0}
    pending = list(enumerate(scenario_steps, 1))
    total = len(scenario_steps)
    restarts = 0
    while pending:
        with open_hdtools() as running:
            try:
                while pending:
                    index, step = pending[0]
                    started = time.monotonic()
                    if step.action == DELETE:
                        phases = hdtools.delete_partition(running, step.number, step.name, used)
                        used.discard(step.number)
                        what = f"Partition {step.number} {step.name!r} gelöscht"
                    else:
                        phases = hdtools.create_partition(running, step.partition, used)
                        used.add(step.number)
                        what = f"Partition {step.number} {step.name!r} ({step.type}) angelegt"
                    pending.pop(0)
                    detail = ", ".join(f"{k} {v:.1f}" for k, v in phases.items())
                    out(f"    {what} [{index}/{total}] ({time.monotonic() - started:.1f} s; {detail})")
                hdtools.leave_hdtools(running)
            except hdtools.HangError as error:
                restarts += 1
                if restarts > MAX_HANG_RESTARTS:
                    raise
                out(f"    {error}; VICE wird neu gestartet ({restarts}/{MAX_HANG_RESTARTS})")
    return restarts


class _ScenarioBuild:
    """State of building one scenario, one method per section of the flow (Spec 031, research R6).

    ``session`` is the VICE session started last. It is ``None`` again after
    the drive has been read; if a step fails, exactly this session is ended.
    ``drive_table`` stays ``None`` without drives.
    """

    def __init__(self, settings: Settings, scenario: Scenario, xserver: XServer, diag: Path,
                 out: Callable[[str], None], today: Callable[[], datetime.date]) -> None:
        self.settings, self.scenario, self.xserver, self.diag = settings, scenario, xserver, diag
        self.out, self.today = out, today
        self.steps = _Steps(out, scenario.name)
        self.warnings: list[str] = []
        self.raw = settings.raw_dir / f"{scenario.name}.dhd"
        self.side = settings.luns_dir / scenario.name
        self.log = diag / "vice.log"
        self.session: ViceSession | None = None
        self.drive_table: tuple[tuple[int, int], ...] | None = None
        self.version = ""
        # Before the steps: the first ``before`` drives; without steps all of them (drives_before_steps).
        self.total = len(scenario.table_drives)
        self.before = scenario.drives_before_count if scenario.steps else self.total

    def run(self) -> BuildResult:
        self.install_all()
        self.add_drives_before_steps()
        self.run_partition_steps()
        self.remove_and_check_drives()
        status, listing = self.read_drive()
        expected = self.check_partitions(status, listing)
        return self.scrub_and_store(expected)

    # --- files and VICE ------------------------------------------------------

    def prepare_files(self) -> None:
        """Empty work file, LUN files of the scenario in their own folder (sparse, research R11)."""
        self.settings.make_dirs()
        remove_lun_files(self.raw)
        self.raw.write_bytes(bytes(self.scenario.image_size_bytes))
        if self.side.exists():
            shutil.rmtree(self.side)
        if self.scenario.drives:
            self.side.mkdir(parents=True)
            for drive in self.scenario.drives:
                with (self.side / lun_path(self.raw, drive).name).open("wb") as handle:
                    handle.truncate(drive.size_bytes)
        self.diag.mkdir(parents=True, exist_ok=True)

    def vice(self, system_disk: bool = True, image: Path | None = None) -> ViceSession:
        self.session = ViceSession(self.settings, self.xserver, image or self.raw, system_disk=system_disk,
                                   log_file=self.log, fixed_size=self.scenario.vice_fixed_size)
        return self.session

    def report_clicks(self, repeated: int) -> None:
        if repeated:
            self.out(f"    Klick auf die Laufwerksanzeige {repeated}-mal wiederholt (Menü nicht geöffnet)")

    def warn_restarts(self, restarts: int, what: str) -> None:
        if restarts:
            self.warnings.append(f"{restarts} VICE-Neustart(s) wegen hängendem {what}")

    def open_hdtools_on(self, image: Path) -> Callable[[], contextlib.AbstractContextManager[ViceSession]]:
        @contextlib.contextmanager
        def open_hdtools() -> Iterator[ViceSession]:
            with self.vice(image=image) as running:
                self.report_clicks(hdtools.enter_config_mode(running, self.xserver, self.settings, self.diag))
                yield running
        return open_hdtools

    @contextlib.contextmanager
    def open_config(self) -> Iterator[ViceSession]:
        with self.vice() as running:
            self.report_clicks(hdtools.click_config_mode(running, self.xserver, self.settings, self.diag))
            yield running

    # --- installation (Spec 026) ---------------------------------------------

    def install_all(self) -> None:
        scenario = self.scenario
        if scenario.installs:
            first, second = scenario.installs
            self.version = self.install(self.raw, 1, first)
            if scenario.install_mode == COMPOSE:
                self.compose(second)
            else:
                self.install(self.raw, 2, second, reinstall=True)
        else:
            with self.vice() as running:
                install_title = ("HD-DOS installiert" if scenario.start_block is None
                                 else f"HD-DOS installiert, Startblock {scenario.start_block}")
                self.steps.run(install_title, lambda: hdtools.install_dos(running, scenario.install_start_block))
                self.version = running.version
        if not self.version.startswith(self.settings.vice_version_expected):
            self.warnings.append(f"VICE-Version {self.version} statt {self.settings.vice_version_expected}")
            self.out(f"  WARNUNG {scenario.name}: {self.warnings[-1]}")

    def install(self, image: Path, number: int, item: ScenarioInstall, reinstall: bool = False) -> str:
        """One installation from ``[[install]]`` with its steps (Spec 026, research D2, D3)."""
        steps = self.steps
        with self.vice(image=image) as running:
            if reinstall:
                steps.run(f"Installation {number}: Installationsmodus gesetzt",
                          lambda: self.report_clicks(hdtools.click_install_mode(running, self.xserver,
                                                                                self.settings, self.diag)))
            title = f"Installation {number}: HD-DOS installiert, Startblock {item.start_block}"
            if not item.clear_below:
                title += " ohne Löschen darunter"
            if item.expect_error:
                title += f", {item.expect_error} (erwartet)"
            steps.run(title, lambda: hdtools.install_dos(running, item.start_block, item.clear_below,
                                                         item.expect_error))
            version = running.version
        if item.steps:
            steps.run(f"Installation {number}: {len(item.steps)} Schritte ausgeführt",
                      lambda: self.warn_restarts(run_steps(item.steps, self.open_hdtools_on(image), self.out),
                                                 "HD-Tools"))
        return version

    def compose(self, second: ScenarioInstall) -> None:
        upper = self.settings.raw_dir / f"{self.scenario.name}.oben.dhd"
        upper.write_bytes(bytes(self.scenario.image_size_bytes))
        self.install(upper, 2, second)
        self.steps.run(f"zusammengesetzt bei Block {second.start_block}",
                       lambda: compose_images(self.raw, upper, second.start_block, self.raw))

    # --- drives (Spec 024, 027) and partition steps ----------------------------

    def hang_saver(self, kind: str) -> Callable[[ViceSession, Exception, int], None]:
        def save_hang(running: ViceSession, error: Exception, number: int) -> None:
            hang_dir = self.diag / f"haenger-{kind}-{number}"
            hang_dir.mkdir(parents=True, exist_ok=True)
            for name in ("config-1-vorher.png", "config-2-menue.png", "config-3-nachher.png"):
                if (self.diag / name).exists():
                    shutil.copyfile(self.diag / name, hang_dir / name)
            _save_diagnosis(self.xserver, running, hang_dir, error)
        return save_hang

    def add_drives_part(self, start: int, stop: int | None) -> Callable[[], None]:
        def run() -> None:
            self.drive_table, restarts = add_drives(self.scenario, self.raw, self.side, self.open_config, self.out,
                                                    self.hang_saver("add-drive"), start, stop)
            self.warn_restarts(restarts, "add drive")
        return run

    def add_drives_before_steps(self) -> None:
        if self.scenario.drives and (self.before or not self.scenario.steps):
            self.steps.run(f"{self.before} Laufwerke eingetragen", self.add_drives_part(0, self.before))

    def run_partition_steps(self) -> None:
        scenario = self.scenario
        if not scenario.steps:
            return
        open_hdtools = self.open_hdtools_on(self.raw)
        summary = (f"{len(scenario.steps)} Schritte ausgeführt" if scenario.uses_steps
                   else f"{len(scenario.partitions)} Partitionen angelegt")
        self.steps.run(summary, lambda: self.warn_restarts(run_steps(scenario.steps, open_hdtools, self.out),
                                                           "HD-Tools"))

    def remove_drives_part(self) -> None:
        self.drive_table, restarts = remove_drives(self.scenario, self.raw, self.open_config, self.out,
                                                   self.hang_saver("remove-drive"))
        self.warn_restarts(restarts, "add drive (Entfernen)")

    def remove_and_check_drives(self) -> None:
        """After the steps: the remaining drives, the files with in_table = false, then the removals."""
        scenario = self.scenario
        if not scenario.drives:
            return
        if scenario.steps and (self.before < self.total or self.before == 0):
            self.steps.run(f"{self.total - self.before} Laufwerke nach den Partitionsschritten eingetragen",
                           self.add_drives_part(self.before, None))
        if scenario.removed_drives:
            # After all steps and drives (Spec 027, research D2).
            count = len(scenario.removed_drives)
            self.steps.run("1 Laufwerk entfernt" if count == 1 else f"{count} Laufwerke entfernt",
                           self.remove_drives_part)
        deviation = drive_order_deviation(scenario, self.drive_table)
        if deviation:
            raise BuildError(f"{deviation}; nichts abgelegt")
        lun_names = sorted(lun.path.name for lun in find_lun_files(self.raw)[1:])
        wanted_names = sorted(lun_path(self.raw, drive).name for drive in scenario.drives)
        if lun_names != wanted_names:
            raise BuildError(f"LUN-Dateien {lun_names} statt {wanted_names}; nichts abgelegt")

    # --- reading, checking, storing ---------------------------------------------

    def read_drive(self) -> tuple[str, tuple[C64Partition, ...]]:
        """Drive status and ``$=P`` without the system disk; then no VICE is running any more."""
        scenario, steps = self.scenario, self.steps
        expect_error = scenario.installs[1].expect_error if scenario.installs else None
        listing: tuple[C64Partition, ...] = ()
        with self.vice(system_disk=False) as running:
            if expect_error:
                # After an aborted reinstallation the HD does not respond (Spec 026, research D7).
                try:
                    status = steps.run("Laufwerksstatus gelesen", lambda: hdtools.drive_status(
                        running, NO_RESPONSE_TIMEOUT))
                except ScreenTimeout:
                    status = NO_RESPONSE
                    self.out(f"  {scenario.name}: Laufwerk antwortet nicht ({NO_RESPONSE_TIMEOUT:.0f} s); $=P entfällt")
            else:
                status = steps.run("Laufwerksstatus gelesen", lambda: hdtools.drive_status(running))
            if status != NO_RESPONSE:
                listing = steps.run("$=P gelesen", lambda: hdtools.read_partition_dir(running))
        self.session = None
        return status, listing

    def check_partitions(self, status: str, listing: tuple[C64Partition, ...]) -> dict:
        scenario = self.scenario
        problems = ([] if status == NO_RESPONSE
                    else missing_or_extra(scenario, listing, [p[0] for p in evaluate(self.raw).partitions]))
        if problems:
            raise BuildError("Partitionen stimmen nicht mit dem Szenario überein (" + "; ".join(problems)
                             + "); nichts abgelegt")
        expected = build_expected(scenario, status, listing, self.drive_table)
        for deviation in expected["deviations"]:
            self.warnings.append(deviation)
            self.out(f"  WARNUNG {scenario.name}: {deviation}")
        if scenario.expect_beyond_end:
            last = scenario.partitions[-1].number
            beyond = {p[0]: p[5] for p in evaluate(self.raw).partitions}
            if not beyond.get(last):
                raise BuildError(f"Partition {last} reicht nicht über das Dateiende hinaus (FR-008)")
        return expected

    def scrub_and_store(self, expected: dict) -> BuildResult:
        settings, scenario, raw = self.settings, self.scenario, self.raw
        scrubbed = settings.tmp_dir / f"{scenario.name}.dhd"
        result = self.steps.run("gescrubbt und Auswertung verglichen", lambda: scrub_generated(raw, scrubbed))
        data = scrubbed.read_bytes()
        scrubbed.unlink()
        lun_files = []
        for drive in sorted(scenario.drives, key=lambda d: (d.scsi_id, d.lun)):
            name = lun_path(raw, drive).name
            pack_zeros_xz(drive.size_bytes, settings.tmp_dir / f"{name}.xz")
            lun_files.append(LunFileEntry(f"{name}.xz", drive.size_bytes, result.sha256_before[name],
                                          result.sha256_after[name]))
        entry = ManifestEntry(
            scenario=scenario.name,
            description=scenario.description,
            vice_version=self.version,
            created=self.today().isoformat(),
            image=f"{scenario.name}.dhd.xz",
            size_bytes=len(data),
            sha256_raw=hashlib.sha256(raw.read_bytes()).hexdigest(),
            sha256_scrubbed=hashlib.sha256(data).hexdigest(),
            zero_ranges=tuple((z.start, z.end) for z in result.zero_ranges if z.file == scrubbed.name),
            deviations=tuple(expected["deviations"]),
            lun_files=tuple(lun_files),
        )
        verify_entry(settings.real_dir, entry, data, lun_dir=settings.tmp_dir)
        status_text = _store(settings, entry, data, stable_json_text(expected), self.out, self.warnings)
        return BuildResult(scenario.name, status_text, diag=self.diag, warnings=tuple(self.warnings))


def build_scenario(
    settings: Settings,
    scenario: Scenario,
    xserver: XServer,
    diag: Path,
    out: Callable[[str], None] = print,
    today: Callable[[], datetime.date] = datetime.date.today,
) -> BuildResult:
    build = _ScenarioBuild(settings, scenario, xserver, diag, out, today)
    build.prepare_files()
    try:
        return build.run()
    except (Exception, KeyboardInterrupt) as error:
        _save_diagnosis(xserver, build.session, diag, error)
        if build.session is not None:
            build.session.quit()
        if isinstance(error, KeyboardInterrupt):
            raise
        message = str(error).split("\n", 1)[0]  # The screen is in fehler.txt in full
        return BuildResult(scenario.name, FAILED, message, diag, tuple(build.warnings))


def _store(settings: Settings, entry: ManifestEntry, data: bytes, expected_text: str,
           out: Callable[[str], None], warnings: list[str]) -> str:
    """Store image, expected values and manifest entry atomically (FR-025, FR-025a)."""
    real = settings.real_dir
    real.mkdir(parents=True, exist_ok=True)
    manifest_path = real / MANIFEST_NAME
    manifest = Manifest.load(manifest_path)
    image_path = real / entry.image
    expected_path = real / f"{entry.scenario}.expected.json"
    previous = manifest.scenarios.get(entry.scenario)

    old_data = unpack_xz(image_path) if image_path.exists() else None
    old_expected = expected_path.read_text(encoding="utf-8") if expected_path.exists() else None
    packed_luns = [settings.tmp_dir / item.image for item in entry.lun_files]
    # The packed LUN files are deterministic (all zeros, fixed settings);
    # the content is compared, so that a damaged file is replaced.
    same_luns = previous is not None and _lun_key(previous) == _lun_key(entry) and all(
        (real / item.image).exists()
        and (real / item.image).read_bytes() == (settings.tmp_dir / item.image).read_bytes()
        for item in entry.lun_files)
    if previous is not None and old_data == data and old_expected == expected_text and same_luns:
        for path in packed_luns:
            path.unlink()
        return UNCHANGED

    if old_data is not None and old_data != data:
        ranges = diff_ranges(old_data, data)
        entry = replace(entry, rebuild_difference=ranges)
        warnings.append(f"Abweichung zur Vorfassung: {describe_ranges(ranges)}")
        out(f"  WARNUNG {entry.scenario}: {warnings[-1]}")
    elif previous is not None and old_data == data:
        entry = replace(entry, created=previous.created, rebuild_difference=previous.rebuild_difference)

    # FR-025: first put all new files as ``*.tmp`` next to their target; if something
    # fails there (packing, full disk), every checked-in file stays unchanged.
    # After that only renames, the manifest last.
    staged: list[tuple[Path, Path]] = []

    def stage(target: Path, write: Callable[[Path], object]) -> None:
        partial = target.with_name(target.name + ".tmp")
        staged.append((partial, target))
        write(partial)

    try:
        for path in packed_luns:
            stage(real / path.name, functools.partial(shutil.copyfile, path))
        packed = pack_xz(data)
        stage(image_path, lambda partial: partial.write_bytes(packed))
        stage(expected_path, lambda partial: partial.write_bytes(expected_text.encode("utf-8")))
        manifest.scenarios[entry.scenario] = entry
        manifest_text = stable_json_text(manifest.to_json()).encode("utf-8")
        stage(manifest_path, lambda partial: partial.write_bytes(manifest_text))
    except BaseException:
        for partial, _target in staged:
            partial.unlink(missing_ok=True)
        raise
    for partial, target in staged:
        os.replace(partial, target)
    for path in packed_luns:
        path.unlink(missing_ok=True)
    if previous is not None:
        kept = {item.image for item in entry.lun_files}
        for item in previous.lun_files:
            if item.image not in kept:
                (real / item.image).unlink(missing_ok=True)
    return OK


def _lun_key(entry: ManifestEntry) -> tuple[tuple[str, int, str], ...]:
    """What determines a LUN file in the result; ``sha256_raw`` may differ from run to run."""
    return tuple((item.image, item.size_bytes, item.sha256_scrubbed) for item in entry.lun_files)
