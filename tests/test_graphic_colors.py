"""Colour sets of the graphic area (Spec 041, contracts/graphic-colors.md)."""

from __future__ import annotations

import dataclasses
import re
import subprocess
import sys

import pytest

from cmd_partitionscout.graphic_colors import DARK, LIGHT, graphic_colors
from cmd_partitionscout.partition_layout import PARTITION_TYPE_COLORS, UNKNOWN_TYPE_COLOR

# The light look before Spec 041; it must not change (FR-014).
LIGHT_VALUES = {
    "row_background": "#ffffff",
    "text": "#000000",
    "row_separator": "#c8c8c8",
    "information_background": "#ececec",
    "warning_note": "#b00000",
    "neutral_note": "#707070",
    "empty_bar": "#d8d8d8",
    "empty_bar_border": "#888888",
    "partition_body": "#ffffff",
    "block_border": "#555555",
    "truncated_border": "#d00000",
    "deleted_outline": "#1f4fbf",
    "marker": "#ff0000",
    "free_fill": "#f4f4f4",
    "free_hatch": "#9a9a9a",
    "free_strip": "#000000",
    "unstored_fill": "#d9d9d9",
    "unstored_hatch": "#6e6e6e",
    "unstored_strip": "#4a4a4a",
    "unused_fill": "#c4c4c4",
    "unused_hatch": "#6c6c6c",
    "unused_strip": "#4a4a4a",
    "missing_fill": "#fbe3e3",
    "missing_hatch": "#d00000",
    "missing_strip": "#d00000",
}

DARK_VALUES = {
    "row_background": "#1e1e1e",
    "text": "#f0f0f0",
    "row_separator": "#505050",
    "information_background": "#2d2d2d",
    "warning_note": "#ff8a80",
    "neutral_note": "#a8a8a8",
    "empty_bar": "#383838",
    "empty_bar_border": "#8a8a8a",
    "partition_body": "#262626",
    "block_border": "#8a8a8a",
    "truncated_border": "#ff5a5a",
    "deleted_outline": "#82aaff",
    "marker": "#ff5a5a",
    "free_fill": "#2b2b2b",
    "free_hatch": "#747474",
    "free_strip": "#f0f0f0",
    "unstored_fill": "#363636",
    "unstored_hatch": "#828282",
    "unstored_strip": "#a0a0a0",
    "unused_fill": "#404040",
    "unused_hatch": "#8a8a8a",
    "unused_strip": "#a0a0a0",
    "missing_fill": "#401e1e",
    "missing_hatch": "#e04848",
    "missing_strip": "#ff5a5a",
}


def test_light_colours_are_unchanged() -> None:
    assert dataclasses.asdict(LIGHT) == LIGHT_VALUES


def test_every_colour_is_required_and_a_hex_value() -> None:
    for field in dataclasses.fields(LIGHT):
        assert field.default is dataclasses.MISSING
        for colors in (LIGHT, DARK):
            assert re.fullmatch("#[0-9a-f]{6}", getattr(colors, field.name)), field.name


def test_colours_and_layout_do_not_need_qt() -> None:
    script = (
        "import sys, cmd_partitionscout.graphic_colors, cmd_partitionscout.partition_layout\n"
        "sys.exit(any(name.startswith('PySide6') for name in sys.modules))"
    )
    assert subprocess.run([sys.executable, "-c", script], check=False, timeout=60).returncode == 0


def test_dark_colours_follow_the_contract() -> None:
    assert dataclasses.asdict(DARK) == DARK_VALUES
    assert graphic_colors(True) is DARK
    assert graphic_colors(False) is LIGHT


# --- contrasts of the dark theme (FR-010, FR-011) -----------------------------

def _luminance(color: str) -> float:
    channels = [int(color[index:index + 2], 16) / 255 for index in (1, 3, 5)]
    red, green, blue = (
        value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4 for value in channels
    )
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def contrast(first: str, second: str) -> float:
    """Contrast ratio of WCAG 2."""
    lighter, darker = sorted((_luminance(first), _luminance(second)), reverse=True)
    return (lighter + 0.05) / (darker + 0.05)


AREAS = ("free", "unstored", "unused", "missing")
BODIES = ("partition_body", *(f"{area}_fill" for area in AREAS))
CONTRASTS = [
    *((text, "information_background", 4.5) for text in ("text", "warning_note", "neutral_note")),
    *(("text", body, 4.5) for body in BODIES),
    *(("text", f"{area}_hatch", 3.0) for area in AREAS),
    *((f"{area}_hatch", f"{area}_fill", 2.0) for area in AREAS),
    *((f"{area}_hatch", "partition_body", 2.0) for area in AREAS),
    *((f"{area}_strip", f"{area}_fill", 3.0) for area in AREAS),
    *((line, body, 3.0) for line in ("marker", "truncated_border", "deleted_outline") for body in BODIES),
    ("marker", "empty_bar", 3.0),
]


def test_contrast_of_black_and_white() -> None:
    assert contrast("#000000", "#ffffff") == pytest.approx(21)


@pytest.mark.parametrize(("front", "back", "minimum"), CONTRASTS)
def test_dark_colours_have_enough_contrast(front: str, back: str, minimum: float) -> None:
    assert contrast(getattr(DARK, front), getattr(DARK, back)) >= minimum


@pytest.mark.parametrize("color", [*PARTITION_TYPE_COLORS.values(), UNKNOWN_TYPE_COLOR])
def test_type_colours_stand_out_from_the_dark_body(color: str) -> None:
    assert contrast(color, DARK.partition_body) >= 3


@pytest.mark.parametrize("colors", [LIGHT, DARK], ids=["light", "dark"])
def test_the_four_hatches_have_different_colours(colors) -> None:
    assert len({getattr(colors, f"{area}_hatch") for area in AREAS}) == len(AREAS)
