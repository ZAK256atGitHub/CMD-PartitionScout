"""Screen of the C64 as text and waiting for output (Spec 021, research R4)."""

from __future__ import annotations

import os
import time
from dataclasses import dataclass
from collections.abc import Callable

SCREEN_START = 0x0400
SCREEN_END = 0x07E7
COLUMNS, ROWS = 40, 25
# Polling interval for the screen; every poll stops the emulation briefly.
# Can be changed with CMDPS_VICE_POLL_SECONDS (experiment on the hangs in HD-Tools).
POLL_SECONDS = float(os.environ.get("CMDPS_VICE_POLL_SECONDS", "0.1"))


class ScreenTimeout(Exception):
    def __init__(self, what: str, text: str, seconds: float) -> None:
        super().__init__(f"Zeitüberschreitung nach {seconds:.0f} s beim Warten auf {what!r}.\n--- Bildschirm ---\n{text}\n------------------")
        self.what, self.text = what, text


def screen_code_to_char(code: int) -> str:
    code &= 0x7F
    if code == 0:
        return "@"
    if 1 <= code <= 26:
        return chr(ord("A") + code - 1)
    if 27 <= code <= 31:
        return "[£]^<"[code - 27]
    if 32 <= code <= 63:
        return chr(code)
    return "."


@dataclass(frozen=True)
class Screen:
    """Text of the screen; ``inverse`` marks inverse characters per line."""

    lines: tuple[str, ...]
    inverse: tuple[str, ...]

    @property
    def text(self) -> str:
        return "\n".join(self.lines)

    def __contains__(self, needle: str) -> bool:
        return needle in self.text

    def inverse_text(self, row: int) -> str:
        """Only the inverse characters of a line (e.g. the active field in HD-Tools)."""
        return "".join(c for c, m in zip(self.lines[row].ljust(COLUMNS), self.inverse[row], strict=False) if m == "^").strip()


def decode_screen(raw: bytes) -> Screen:
    lines, marks = [], []
    for row in range(ROWS):
        chunk = raw[row * COLUMNS:(row + 1) * COLUMNS]
        lines.append("".join(screen_code_to_char(b) for b in chunk).rstrip())
        marks.append("".join("^" if b & 0x80 else " " for b in chunk))
    return Screen(tuple(lines), tuple(marks))


def wait_for(
    read: Callable[[], Screen],
    predicate: Callable[[Screen], bool],
    timeout: float,
    what: str,
    clock: Callable[[], float] = time.monotonic,
    sleep: Callable[[float], None] = time.sleep,
) -> Screen:
    """Poll the screen every ``POLL_SECONDS`` until ``predicate`` holds."""
    deadline = clock() + timeout
    while True:
        screen = read()
        if predicate(screen):
            return screen
        if clock() > deadline:
            raise ScreenTimeout(what, screen.text, timeout)
        sleep(POLL_SECONDS)
