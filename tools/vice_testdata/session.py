"""A VICE session (x64sc with CMD HD) in its own X server (Spec 021, research R2, R3, R7).

Every step starts a fresh VICE (FR-015). VICE runs with its own config
folder (``XDG_CONFIG_HOME``) and without ``-default``, so that the window
size is fixed and the user's settings stay untouched.
"""

from __future__ import annotations

import contextlib
import os
import subprocess
import time
from pathlib import Path
from collections.abc import Callable

from tools.vice_testdata.config import Settings
from tools.vice_testdata.monitor import Monitor, MonitorError, free_port
from tools.vice_testdata.screen import SCREEN_END, SCREEN_START, Screen, decode_screen, wait_for
from tools.vice_testdata.xdisplay import XServer, stop_process_group

WINDOW = {"Window0Xpos": 0, "Window0Ypos": 0, "Window0Width": 800, "Window0Height": 700}
START_ATTEMPTS = 3
# Without a version entry VICE 3.9 shows a warning dialog at start.
VICE_CONFIG_VERSION = "3.9"
BOOT_TIMEOUT = 30.0
# For debugging (docs/VICE_HAENGER_CMD_HD.md): CMDPS_VICE_WARP=0 lets VICE run in
# real time; CMDPS_VICE_TIMEOUT_FACTOR then lengthens all waiting times.
WARP = os.environ.get("CMDPS_VICE_WARP", "1") != "0"
TIMEOUT_FACTOR = float(os.environ.get("CMDPS_VICE_TIMEOUT_FACTOR", "1"))


def write_vicerc(config_home: Path) -> Path:
    """Own ``vicerc`` with a fixed window geometry (research R7)."""
    path = config_home / "vice" / "vicerc"
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = ["[Version]", f"ConfigVersion={VICE_CONFIG_VERSION}", "", "[C64SC]"]
    lines += [f"{key}={value}" for key, value in WINDOW.items()]
    lines += ["SaveResourcesOnExit=0", "ConfirmOnExit=0", "SoundDeviceName=\"dummy\"", "StartMinimized=0"]
    path.write_text("\n".join(lines) + "\n", encoding="ascii")
    return path


class ViceSession:
    """Context manager around a running x64sc with binary monitor."""

    def __init__(
        self,
        settings: Settings,
        xserver: XServer,
        hd_image: Path,
        system_disk: bool = True,
        log_file: Path | None = None,
        fixed_size: int = 0,
    ) -> None:
        self.settings = settings
        self.xserver = xserver
        self.hd_image = Path(hd_image)
        self.system_disk = system_disk
        self.log_file = log_file
        self.fixed_size = fixed_size
        self.process: subprocess.Popen | None = None
        self.monitor: Monitor | None = None
        self.version: str = ""

    def _command(self, port: int) -> list[str]:
        command = [
            str(self.settings.x64sc),
            "-sounddev", "dummy", *(["-warp"] if WARP else []),
            "-drive8type", "4844", "-drive8truedrive", "-drive8fixedsize", str(self.fixed_size),
            "-8", str(self.hd_image),
            "-binarymonitor", "-binarymonitoraddress", f"ip4://127.0.0.1:{port}",
        ]
        if self.system_disk and self.settings.system_disk is not None:
            command += ["-drive9type", str(self.settings.system_disk_drive_type), "-drive9truedrive",
                        "-9", str(self.settings.system_disk)]
        return command

    def _environment(self) -> dict[str, str]:
        env = dict(os.environ)
        env.pop("WAYLAND_DISPLAY", None)
        env["DISPLAY"] = self.xserver.display
        env["XDG_CONFIG_HOME"] = str(self.settings.vice_config_dir)
        if self.settings.user_rom_dir.name == "vice":
            env["XDG_DATA_HOME"] = str(self.settings.user_rom_dir.parent)
        env["GDK_BACKEND"] = "x11"
        return env

    def __enter__(self) -> ViceSession:
        write_vicerc(self.settings.vice_config_dir)
        last_error: Exception | None = None
        for _attempt in range(START_ATTEMPTS):
            port = free_port()
            log = open(self.log_file, "ab") if self.log_file else None  # closed below
            try:
                self.process = subprocess.Popen(
                    self._command(port), env=self._environment(),
                    stdout=log if log is not None else subprocess.DEVNULL, stderr=subprocess.STDOUT,
                    stdin=subprocess.DEVNULL, start_new_session=True,
                )
            finally:
                if log is not None:
                    log.close()
            try:
                self.monitor = Monitor(port, timeout=20, alive=lambda: self.process.poll() is None)
                self.version = self.monitor.info()
                self.monitor.resume()
                return self
            except (MonitorError, OSError) as error:
                last_error = error
                stop_process_group(self.process)
        raise MonitorError(f"VICE startet nicht ({last_error})")

    def __exit__(self, *exc) -> None:
        self.quit()

    def quit(self) -> None:
        if self.monitor is not None:
            self.monitor.quit()
            self.monitor = None
        if self.process is not None:
            with contextlib.suppress(subprocess.TimeoutExpired):
                self.process.wait(timeout=5)
            stop_process_group(self.process)
            self.process = None

    @property
    def active_monitor(self) -> Monitor:
        """Monitor of the running VICE; error if VICE is not running."""
        if self.monitor is None:
            raise MonitorError("VICE läuft nicht")
        return self.monitor

    # --- Screen and keyboard -------------------------------------------------

    def screen(self) -> Screen:
        raw = self.active_monitor.mem_get(SCREEN_START, SCREEN_END)
        self.active_monitor.resume()
        return decode_screen(raw)

    def memory(self, start: int, end: int, memspace: int = 0) -> bytes:
        data = self.active_monitor.mem_get(start, end, memspace)
        self.active_monitor.resume()
        return data

    def type(self, keys: str) -> None:
        self.active_monitor.feed(keys)
        self.active_monitor.resume()

    def wait(self, predicate: Callable[[Screen], bool], what: str, timeout: float = 30.0) -> Screen:
        return wait_for(self.screen, predicate, timeout * TIMEOUT_FACTOR, what)

    def wait_text(self, text: str, timeout: float = 30.0) -> Screen:
        return self.wait(lambda screen: text in screen, text, timeout)

    def type_and_wait(self, keys: str, expect: str, timeout: float = 30.0) -> Screen:
        self.type(keys)
        return self.wait_text(expect, timeout)

    def wait_ready(self, timeout: float = BOOT_TIMEOUT) -> Screen:
        return self.wait_text("READY.", timeout)

    def ready_count(self) -> int:
        return self.screen().text.count("READY.")

    def run_direct(self, line: str, timeout: float = 60.0) -> Screen:
        """Type a line in direct mode and wait for the next READY."""
        self.type("\x93")  # Clear the screen (CLR)
        self.wait(lambda s: "READY." not in s, "leerer Bildschirm", 10)
        self.type(line + "\r")
        return self.wait(lambda s: "READY." in s, f"Ende von {line!r}", timeout)

    def settle(self, seconds: float = 0.3) -> None:
        time.sleep(seconds)
