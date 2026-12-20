"""Spec 019: size calculation for the splitter between upper and lower area."""

from cmd_partitionscout.area_split import (
    DEFAULT_TABLES_TOP_HEIGHT,
    GROUP_ANALYSIS,
    GROUP_STRETCH,
    GROUP_TABLES,
    group_for,
    split_sizes,
)


def test_group_for_maps_analysis_and_tables() -> None:
    assert group_for(True) == GROUP_ANALYSIS
    assert group_for(False) == GROUP_TABLES
    assert GROUP_TABLES != GROUP_ANALYSIS


def test_stretch_per_group() -> None:
    assert GROUP_STRETCH[GROUP_TABLES] == (0, 1)
    assert GROUP_STRETCH[GROUP_ANALYSIS] == (3, 2)


def test_tables_default_is_320() -> None:
    assert DEFAULT_TABLES_TOP_HEIGHT == 320
    assert split_sizes(GROUP_TABLES, 678, None, 189, 134) == (320, 358)


def test_analysis_default_is_three_to_two() -> None:
    assert split_sizes(GROUP_ANALYSIS, 678, None, 189, 134) == (407, 271)


def test_tables_use_stored_pixel_height() -> None:
    assert split_sizes(GROUP_TABLES, 678, 450, 189, 134) == (450, 228)


def test_analysis_uses_stored_ratio() -> None:
    assert split_sizes(GROUP_ANALYSIS, 1000, 0.25, 189, 134) == (250, 750)


def test_top_minimum_limits_small_values() -> None:
    assert split_sizes(GROUP_TABLES, 678, 50, 189, 134) == (189, 489)
    assert split_sizes(GROUP_ANALYSIS, 678, 0.01, 189, 134) == (189, 489)


def test_bottom_minimum_limits_large_values() -> None:
    assert split_sizes(GROUP_TABLES, 678, 650, 189, 134) == (544, 134)
    assert split_sizes(GROUP_ANALYSIS, 678, 0.99, 189, 134) == (544, 134)


def test_too_low_window_keeps_top_minimum() -> None:
    assert split_sizes(GROUP_TABLES, 250, None, 189, 134) == (189, 61)


def test_sum_always_equals_total() -> None:
    for group in (GROUP_TABLES, GROUP_ANALYSIS):
        for stored in (None, 0.1, 0.5, 0.9) if group == GROUP_ANALYSIS else (None, 0, 200, 900):
            for total in (300, 678, 1200):
                top, bottom = split_sizes(group, total, stored, 189, 134)
                assert top + bottom == total
