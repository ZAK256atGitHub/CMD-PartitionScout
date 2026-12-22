"""The inventory of shipped components (Spec 038, T025; contracts/inventory.md)."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest

from tools.release import inventory, qt_notices

pytestmark = pytest.mark.skipif(sys.version_info < (3, 11), reason="tomllib ab Python 3.11")

PROJECT_DIR = Path(__file__).resolve().parent.parent
LICENSES = PROJECT_DIR / "packaging" / "licenses"


def _data() -> dict:
    return json.loads((LICENSES / "inventory.json").read_text(encoding="utf-8"))


def test_inventory_loads_and_every_shown_text_exists() -> None:
    loaded = inventory.load(LICENSES / "inventory.json")
    assert loaded.entries
    assert inventory.missing_texts(loaded, LICENSES) == []
    assert all(entry.source_url.startswith("https://") for entry in loaded.entries)


def test_every_text_file_is_used_by_an_entry() -> None:
    used = {entry["text_file"] for entry in _data()["components"] if entry["text_file"]}
    present = {path.name for path in LICENSES.glob("*.txt")}
    assert present == used


def test_qt_version_of_the_text_is_the_one_of_the_lock_file() -> None:
    lock = (PROJECT_DIR / "requirements-lock.txt").read_text(encoding="utf-8")
    qt = re.search(r"^PySide6_Essentials==([\d.]+)$", lock, flags=re.MULTILINE)
    assert qt, "PySide6_Essentials fehlt in requirements-lock.txt"
    assert _data()["qt_version_of_third_party_text"] == qt.group(1)
    text = (LICENSES / "qt-third-party.txt").read_text(encoding="utf-8")
    assert qt_notices.header_version(text) == qt.group(1)


def test_pyinstaller_version_is_the_one_of_the_build_requirements() -> None:
    build = (PROJECT_DIR / "packaging" / "requirements-build.txt").read_text(encoding="utf-8")
    pinned = re.search(r"^pyinstaller==([\d.]+)$", build, flags=re.MULTILINE)
    entry = next(e for e in _data()["components"] if e["name"].startswith("PyInstaller"))
    assert pinned and entry["version"] == pinned.group(1)


def test_platform_plugins_are_the_same_as_in_the_self_test() -> None:
    from cmd_partitionscout import self_test

    assert inventory.PLATFORM_PLUGINS == self_test.PLATFORM_PLUGINS


def _good() -> dict:
    return {"qt_version_of_third_party_text": "6.12.1", "components": [
        {"name": "A", "version": "{python}", "license_name": "MIT", "source_url": "https://a", "text_file": "a.txt",
         "files": ["_internal/liba.so*"], "shown": True},
        {"name": "B", "version": "", "license_name": "LGPL", "source_url": "https://b", "text_file": "",
         "files": [], "shown": False},
    ]}


def test_valid_example_parses() -> None:
    parsed = inventory.parse(_good())
    assert [entry.name for entry in parsed.entries] == ["A", "B"] and parsed.qt_version == "6.12.1"


@pytest.mark.parametrize(("change", "message"), [
    (lambda d: d["components"][1].update(name="A"), "mehrfach"),
    (lambda d: d["components"][0].pop("shown"), "shown"),
    (lambda d: d["components"][0].update(text_file=""), "text_file"),
    (lambda d: d["components"][1].update(text_file="b.txt"), "text_file"),
    (lambda d: d["components"][0].update(source_url="http://a"), "https"),
    (lambda d: d["components"][0].update(version="{perl}"), "Platzhalter"),
    (lambda d: d["components"][0].update(files="x"), "files"),
    (lambda d: d.pop("qt_version_of_third_party_text"), "qt_version"),
])
def test_invalid_examples_are_refused(change, message) -> None:
    data = _good()
    change(data)
    with pytest.raises(ValueError, match=message):
        inventory.parse(data)


def test_windows_libraries_are_found_by_their_ending(tmp_path, monkeypatch) -> None:
    """On Windows every file counts as executable for ``os.access`` (Spec 040)."""
    monkeypatch.setattr(inventory, "HAS_EXECUTABLE_BIT", False)
    for name in ("app.exe", "Qt6Core.DLL", "_ssl.pyd", "METADATA", "README.txt"):
        (tmp_path / name).write_bytes(b"")
        (tmp_path / name).chmod(0o755)
    assert sorted(inventory.shipped_files(tmp_path)) == ["Qt6Core.DLL", "_ssl.pyd", "app.exe"]
