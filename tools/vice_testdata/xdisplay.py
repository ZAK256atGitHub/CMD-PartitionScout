"""Own virtual X server, screenshot and mouse click (Spec 021, research R2, R7).

Xvfb runs in its own process group; cleaning up only ends this group.
Screenshot and click via ``ctypes`` (libX11, libXtst).
"""

from __future__ import annotations

import contextlib
import ctypes
import ctypes.util
import os
import signal
import struct
import subprocess
import time
import zlib
from pathlib import Path
from typing import Any

from tools.vice_testdata.config import SCREEN_HEIGHT, SCREEN_WIDTH, Settings

X11_SOCKET_DIR = Path("/tmp/.X11-unix")


def stop_process_group(process: subprocess.Popen, grace: float = 3.0) -> None:
    """End the process group of a process started by this tool."""
    if process.poll() is not None:
        return
    try:
        os.killpg(process.pid, signal.SIGTERM)
    except ProcessLookupError:
        return
    try:
        process.wait(timeout=grace)
    except subprocess.TimeoutExpired:
        with contextlib.suppress(ProcessLookupError):
            os.killpg(process.pid, signal.SIGKILL)
        process.wait(timeout=grace)


class _XImage(ctypes.Structure):
    _fields_ = [
        ("width", ctypes.c_int), ("height", ctypes.c_int), ("xoffset", ctypes.c_int),
        ("format", ctypes.c_int), ("data", ctypes.POINTER(ctypes.c_ubyte)),
        ("byte_order", ctypes.c_int), ("bitmap_unit", ctypes.c_int),
        ("bitmap_bit_order", ctypes.c_int), ("bitmap_pad", ctypes.c_int),
        ("depth", ctypes.c_int), ("bytes_per_line", ctypes.c_int),
        ("bits_per_pixel", ctypes.c_int),
    ]


def _libraries():
    x11 = ctypes.CDLL(ctypes.util.find_library("X11") or "libX11.so.6")
    xtst = ctypes.CDLL(ctypes.util.find_library("Xtst") or "libXtst.so.6")
    x11.XOpenDisplay.argtypes = [ctypes.c_char_p]
    x11.XOpenDisplay.restype = ctypes.c_void_p
    x11.XCloseDisplay.argtypes = [ctypes.c_void_p]
    x11.XDefaultRootWindow.argtypes = [ctypes.c_void_p]
    x11.XDefaultRootWindow.restype = ctypes.c_ulong
    x11.XGetImage.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_int, ctypes.c_int,
                              ctypes.c_uint, ctypes.c_uint, ctypes.c_ulong, ctypes.c_int]
    x11.XGetImage.restype = ctypes.POINTER(_XImage)
    x11.XFlush.argtypes = [ctypes.c_void_p]
    x11.XSync.argtypes = [ctypes.c_void_p, ctypes.c_int]
    x11.XFree.argtypes = [ctypes.c_void_p]
    xtst.XTestFakeMotionEvent.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_ulong]
    xtst.XTestFakeButtonEvent.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_int, ctypes.c_ulong]
    return x11, xtst


def write_png(path: Path, width: int, height: int, rows: list[bytes]) -> None:
    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    raw = b"".join(b"\x00" + row for row in rows)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b"")
    Path(path).write_bytes(png)


class XServer:
    """Context manager: starts Xvfb on a free display number."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.number: int | None = None
        self.process: subprocess.Popen | None = None
        # ctypes libraries X11 and Xtst, loaded on start.
        self._x11: Any = None
        self._xtst: Any = None

    @property
    def display(self) -> str:
        return f":{self.number}"

    @staticmethod
    def _free_number(start: int = 90) -> int:
        for number in range(start, start + 100):
            if not (X11_SOCKET_DIR / f"X{number}").exists() and not Path(f"/tmp/.X{number}-lock").exists():
                return number
        raise RuntimeError("Keine freie X-Bildschirmnummer gefunden")

    def __enter__(self) -> XServer:
        self.number = self._free_number()
        self.process = subprocess.Popen(
            [str(self.settings.xvfb), self.display, "-screen", "0", f"{SCREEN_WIDTH}x{SCREEN_HEIGHT}x24", "-nolisten", "tcp"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True,
        )
        deadline = time.monotonic() + 10
        while not (X11_SOCKET_DIR / f"X{self.number}").exists():
            if self.process.poll() is not None or time.monotonic() > deadline:
                self.__exit__(None, None, None)
                raise RuntimeError(f"Xvfb {self.display} startet nicht")
            time.sleep(0.05)
        self._x11, self._xtst = _libraries()
        return self

    def __exit__(self, *exc) -> None:
        if self.process is not None:
            stop_process_group(self.process)

    def _open(self):
        handle = self._x11.XOpenDisplay(self.display.encode())
        if not handle:
            raise RuntimeError(f"X-Bildschirm {self.display} lässt sich nicht öffnen")
        return handle

    def screenshot(self, path: Path) -> Path:
        handle = self._open()
        try:
            image_ptr = self._x11.XGetImage(handle, self._x11.XDefaultRootWindow(handle), 0, 0,
                                            SCREEN_WIDTH, SCREEN_HEIGHT, 0xFFFFFFFF, 2)
            image = image_ptr.contents
            stride = image.bytes_per_line
            buffer = ctypes.string_at(image.data, stride * SCREEN_HEIGHT)
            rows = []
            for row in range(SCREEN_HEIGHT):
                line = buffer[row * stride:row * stride + SCREEN_WIDTH * 4]
                pixels = bytearray(SCREEN_WIDTH * 3)
                pixels[0::3] = line[2::4]
                pixels[1::3] = line[1::4]
                pixels[2::3] = line[0::4]
                rows.append(bytes(pixels))
        finally:
            self._x11.XCloseDisplay(handle)
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        write_png(path, SCREEN_WIDTH, SCREEN_HEIGHT, rows)
        return Path(path)

    def light_fraction(self, x: int, y: int, radius: int = 4) -> float:
        """Share of bright pixels in the square around (x, y); bright means R+G+B above 600."""
        left, top = max(0, x - radius), max(0, y - radius)
        width = min(SCREEN_WIDTH, x + radius + 1) - left
        height = min(SCREEN_HEIGHT, y + radius + 1) - top
        handle = self._open()
        try:
            image = self._x11.XGetImage(handle, self._x11.XDefaultRootWindow(handle), left, top,
                                        width, height, 0xFFFFFFFF, 2).contents
            stride = image.bytes_per_line
            buffer = ctypes.string_at(image.data, stride * height)
        finally:
            self._x11.XCloseDisplay(handle)
        light = 0
        for row in range(height):
            line = buffer[row * stride:row * stride + width * 4]
            light += sum(1 for i in range(0, width * 4, 4) if line[i] + line[i + 1] + line[i + 2] > 600)
        return light / (width * height)

    def click(self, x: int, y: int, button: int = 1) -> None:
        handle = self._open()
        try:
            self._xtst.XTestFakeMotionEvent(handle, -1, x, y, 0)
            self._x11.XSync(handle, 0)
            time.sleep(0.2)
            self._xtst.XTestFakeButtonEvent(handle, button, 1, 0)
            self._x11.XSync(handle, 0)
            time.sleep(0.1)
            self._xtst.XTestFakeButtonEvent(handle, button, 0, 0)
            self._x11.XSync(handle, 0)
            time.sleep(0.3)
        finally:
            self._x11.XCloseDisplay(handle)
