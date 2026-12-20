"""The helper for snapshot files (Spec 030, research R7)."""

from __future__ import annotations

from pathlib import Path

import pytest

from snapshots import UPDATE_VARIABLE, assert_matches_snapshot, to_text


def test_equal_content_passes(tmp_path: Path) -> None:
    (tmp_path / "a.json").write_text(to_text({"b": [1, "ä"], "a": None}), encoding="utf-8")
    assert_matches_snapshot("a", {"a": None, "b": [1, "ä"]}, tmp_path)


def test_format_is_sorted_indented_utf8_with_final_newline() -> None:
    assert to_text({"b": "ü", "a": 1}) == '{\n  "a": 1,\n  "b": "ü"\n}\n'


def test_a_difference_fails_with_a_diff(tmp_path: Path) -> None:
    (tmp_path / "a.json").write_text(to_text({"text": "alt"}), encoding="utf-8")
    with pytest.raises(AssertionError) as error:
        assert_matches_snapshot("a", {"text": "neu"}, tmp_path)
    assert '-  "text": "alt"' in str(error.value)
    assert '+  "text": "neu"' in str(error.value)


def test_a_missing_file_is_written_and_fails(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.delenv(UPDATE_VARIABLE, raising=False)
    with pytest.raises(AssertionError, match="a.json neu geschrieben"):
        assert_matches_snapshot("a", {"x": 1}, tmp_path)
    assert (tmp_path / "a.json").read_bytes() == to_text({"x": 1}).encode()
    assert_matches_snapshot("a", {"x": 1}, tmp_path)


def test_the_variable_rewrites_an_existing_file_and_fails(tmp_path: Path, monkeypatch) -> None:
    (tmp_path / "a.json").write_text(to_text({"x": 1}), encoding="utf-8")
    monkeypatch.setenv(UPDATE_VARIABLE, "1")
    with pytest.raises(AssertionError, match="neu geschrieben"):
        assert_matches_snapshot("a", {"x": 2}, tmp_path)
    assert (tmp_path / "a.json").read_text(encoding="utf-8") == to_text({"x": 2})
