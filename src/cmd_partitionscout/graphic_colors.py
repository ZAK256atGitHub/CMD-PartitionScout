"""Colours of the graphic area for light and dark system themes (Spec 041).

Free of Qt. The strip colours of the partition types are the same in both
themes and stay in ``partition_layout``.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class GraphicColors:
    """All theme dependent colours of the disk rows and the legend."""

    # Rows, empty area and gaps between blocks.
    row_background: str
    # Information panel and blocks.
    text: str
    row_separator: str
    information_background: str
    # Notes in the information panel (Spec 012, 015).
    warning_note: str
    neutral_note: str
    # Bar of a disk without drawn blocks.
    empty_bar: str
    empty_bar_border: str
    # Blocks (Spec 020): light or dark body below the coloured strip.
    partition_body: str
    block_border: str
    # Dashed border of partitions reaching behind the file end.
    truncated_border: str
    # Dashed outline of the former area of a selected remnant (Spec 029).
    deleted_outline: str
    # CMD-HD marker line.
    marker: str
    # Special areas: fill and hatch of the body, colour of the strip.
    free_fill: str
    free_hatch: str
    free_strip: str
    unstored_fill: str
    unstored_hatch: str
    unstored_strip: str
    unused_fill: str
    unused_hatch: str
    unused_strip: str
    missing_fill: str
    missing_hatch: str
    missing_strip: str


LIGHT = GraphicColors(
    row_background="#ffffff",
    text="#000000",
    row_separator="#c8c8c8",
    information_background="#ececec",
    warning_note="#b00000",
    neutral_note="#707070",
    empty_bar="#d8d8d8",
    empty_bar_border="#888888",
    partition_body="#ffffff",
    block_border="#555555",
    truncated_border="#d00000",
    deleted_outline="#1f4fbf",
    marker="#ff0000",
    free_fill="#f4f4f4",
    free_hatch="#9a9a9a",
    free_strip="#000000",
    unstored_fill="#d9d9d9",
    unstored_hatch="#6e6e6e",
    unstored_strip="#4a4a4a",
    unused_fill="#c4c4c4",
    unused_hatch="#6c6c6c",
    unused_strip="#4a4a4a",
    missing_fill="#fbe3e3",
    missing_hatch="#d00000",
    missing_strip="#d00000",
)

# The contrasts are fixed in specs/041-dark-graphic-area/contracts and tested.
DARK = GraphicColors(
    row_background="#1e1e1e",
    text="#f0f0f0",
    row_separator="#505050",
    information_background="#2d2d2d",
    warning_note="#ff8a80",
    neutral_note="#a8a8a8",
    empty_bar="#383838",
    empty_bar_border="#8a8a8a",
    partition_body="#262626",
    block_border="#8a8a8a",
    truncated_border="#ff5a5a",
    deleted_outline="#82aaff",
    marker="#ff5a5a",
    free_fill="#2b2b2b",
    free_hatch="#747474",
    free_strip="#f0f0f0",
    unstored_fill="#363636",
    unstored_hatch="#828282",
    unstored_strip="#a0a0a0",
    unused_fill="#404040",
    unused_hatch="#8a8a8a",
    unused_strip="#a0a0a0",
    missing_fill="#401e1e",
    missing_hatch="#e04848",
    missing_strip="#ff5a5a",
)


def graphic_colors(dark: bool) -> GraphicColors:
    return DARK if dark else LIGHT
