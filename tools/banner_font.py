"""Own 5x7 pixel font for the word mark of the banner (Spec 037).

Drawn by Claude (AI by Anthropic); not the character set of the C64. Each
glyph is 5 columns wide and 7 rows high ('#' set, '.' empty); a glyph with a
descender would have 9 rows. Only the characters of the word mark exist.
"""

from __future__ import annotations

ADVANCE = 6  # columns per character, glyph plus one empty column

GLYPHS: dict[str, tuple[str, ...]] = {
    "C": (".###.", "#...#", "#....", "#....", "#....", "#...#", ".###."),
    "M": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    "D": ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "a": (".....", ".....", ".###.", "....#", ".####", "#...#", ".####"),
    "c": (".....", ".....", ".###.", "#....", "#....", "#...#", ".###."),
    "i": ("..#..", ".....", ".##..", "..#..", "..#..", "..#..", ".###."),
    "n": (".....", ".....", "#.##.", "##..#", "#...#", "#...#", "#...#"),
    "o": (".....", ".....", ".###.", "#...#", "#...#", "#...#", ".###."),
    "r": (".....", ".....", "#.##.", "##..#", "#....", "#....", "#...."),
    "t": (".#...", ".#...", "####.", ".#...", ".#...", ".#..#", "..##."),
    "u": (".....", ".....", "#...#", "#...#", "#...#", "#..##", ".##.#"),
    " ": (".....",) * 7,
}


def cells(text: str) -> list[tuple[int, int]]:
    """(column, row) of every set cell of the text; row 0 is the top of a glyph.

    Raises ValueError naming a character without a glyph.
    """
    result = []
    for index, char in enumerate(text):
        glyph = GLYPHS.get(char)
        if glyph is None:
            raise ValueError(f"Zeichen fehlt in der Pixelschrift: {char!r}")
        for row, line in enumerate(glyph):
            for column, pixel in enumerate(line):
                if pixel == "#":
                    result.append((index * ADVANCE + column, row))
    return result


def text_width(text: str) -> int:
    """Width of the text in cells, without the empty column after the last glyph."""
    return len(text) * ADVANCE - 1 if text else 0
