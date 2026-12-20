"""Split between the upper area (tabs) and the lower area (disks) – Spec 019.

Pure calculation without widgets: two tab groups keep their own split.
"Tabellen" (Partitionen, DevBlock) remembers the upper height in pixels,
"Analyse" remembers the share of the upper area in the total height.
"""

GROUP_TABLES = "tables"
GROUP_ANALYSIS = "analysis"

# Start values match the layout before Spec 019 (Spec 014 and Spec 017).
DEFAULT_TABLES_TOP_HEIGHT = 320
DEFAULT_ANALYSIS_RATIO = (3, 2)

# Stretch factors (upper, lower) while a group is active: they decide how a
# change of the window height is shared between both areas.
GROUP_STRETCH = {
    GROUP_TABLES: (0, 1),
    GROUP_ANALYSIS: DEFAULT_ANALYSIS_RATIO,
}


def group_for(is_analysis: bool) -> str:
    return GROUP_ANALYSIS if is_analysis else GROUP_TABLES


def split_sizes(
    group: str,
    total: int,
    stored: int | float | None,
    top_min: int,
    bottom_min: int,
) -> tuple[int, int]:
    """Heights (upper, lower) for ``group`` within ``total`` pixels.

    ``stored`` is the value the user dragged for this group (pixels for
    tables, share for analysis) or ``None`` for the start value. Both
    minimum heights are kept; if the total is too small for both, the
    upper minimum wins.
    """
    if group == GROUP_ANALYSIS:
        if stored is None:
            upper, lower = DEFAULT_ANALYSIS_RATIO
            stored = upper / (upper + lower)
        top = round(total * stored)
    else:
        top = DEFAULT_TABLES_TOP_HEIGHT if stored is None else int(stored)
    top = max(top_min, min(top, total - bottom_min))
    return top, total - top
