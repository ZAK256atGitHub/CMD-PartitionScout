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
    entries = [e for e in _data()["components"] if e["name"].startswith("PyInstaller")]
    assert pinned and [(e["systems"], e["version"]) for e in entries] == [
        (["linux"], pinned.group(1)), (["windows"], pinned.group(1)), (["macos"], pinned.group(1))]


def test_platform_plugins_are_the_same_as_in_the_self_test() -> None:
    from cmd_partitionscout import self_test

    assert inventory.PLATFORM_PLUGINS == self_test.PLATFORM_PLUGINS


def _good() -> dict:
    return {"qt_version_of_third_party_text": "6.12.1", "components": [
        {"name": "A", "version": "{python}", "license_name": "MIT", "source_url": "https://a", "text_file": "a.txt",
         "files": ["_internal/liba.so*"], "shown": True, "systems": ["linux"]},
        {"name": "B", "version": "", "license_name": "LGPL", "source_url": "https://b", "text_file": "",
         "files": [], "shown": False, "systems": ["linux", "windows"]},
    ]}


def test_valid_example_parses() -> None:
    parsed = inventory.parse(_good())
    assert [entry.name for entry in parsed.entries] == ["A", "B"] and parsed.qt_version == "6.12.1"


@pytest.mark.parametrize(("change", "message"), [
    (lambda d: d["components"][1].update(name="A"), "mehrfach"),
    (lambda d: d["components"][0].pop("shown"), "shown"),
    (lambda d: d["components"][0].pop("systems"), "systems"),
    (lambda d: d["components"][0].update(systems=[]), "systems"),
    (lambda d: d["components"][0].update(systems=["beos"]), "systems"),
    (lambda d: d["components"][0].update(systems=["linux", "linux"]), "systems"),
    (lambda d: d["components"][0].update(systems="linux"), "systems"),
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


# --- one list for several systems (Spec 040 T014) ----------------------------------

def test_the_same_name_is_allowed_for_different_systems() -> None:
    data = _good()
    data["components"][1].update(name="A", systems=["windows"])
    parsed = inventory.parse(data)
    assert [len(parsed.for_system(system).entries) for system in inventory.SYSTEMS] == [1, 1, 0]


def _windows_package(tmp_path: Path, *extra: str) -> Path:
    """The files of a Windows package after pruning, with the names of the real wheels."""
    names = ("cmd-partitionscout.exe", "README.txt", "_internal/python314.dll", "_internal/python3.dll",
             "_internal/_ssl.pyd", "_internal/libcrypto-3-arm64.dll", "_internal/libssl-3.dll",
             "_internal/libffi-8.dll", "_internal/VCRUNTIME140.dll", "_internal/VCRUNTIME140_1.dll",
             "_internal/PySide6/QtCore.pyd", "_internal/PySide6/pyside6.abi3.dll", "_internal/PySide6/Qt6Core.dll",
             "_internal/PySide6/MSVCP140_1.dll", "_internal/shiboken6/Shiboken.pyd",
             "_internal/shiboken6/shiboken6.abi3.dll", "_internal/shiboken6/MSVCP140.dll",
             "_internal/PySide6/plugins/platforms/qwindows.dll")
    folder = tmp_path / "package"
    for name in (*names, *extra):
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_bytes(b"")
    info = folder / "_internal" / "pyside6_essentials-6.12.1.dist-info"
    info.mkdir()
    (info / "METADATA").write_text(f"Version: {_data()['qt_version_of_third_party_text']}\n", encoding="utf-8")
    return folder


def test_windows_package_is_covered_without_unused_patterns(tmp_path) -> None:
    loaded = inventory.load(LICENSES / "inventory.json")
    result = inventory.check_folder(_windows_package(tmp_path), loaded, "windows")
    assert result.ok and result.uncovered == [] and result.unused_patterns == []
    assert result.files == 17
    # The Linux entries do not count for Windows and the other way round.
    assert inventory.check_folder(tmp_path / "package", loaded, "linux").missing_platforms == ["xcb", "wayland"]


def test_unknown_dll_is_reported(tmp_path, capsys) -> None:
    folder = _windows_package(tmp_path, "_internal/sqlite3.dll")
    assert inventory.run_check(folder, PROJECT_DIR, sys.stdout, sys.stderr, "windows") == 1
    assert "_internal/sqlite3.dll" in capsys.readouterr().err


def test_missing_windows_plugin_is_reported(tmp_path) -> None:
    folder = _windows_package(tmp_path)
    (folder / "_internal/PySide6/plugins/platforms/qwindows.dll").unlink()
    result = inventory.check_folder(folder, inventory.load(LICENSES / "inventory.json"), "windows")
    assert result.missing_platforms == ["windows"] and not result.ok


# --- macOS (Spec 042 T008) -----------------------------------------------------------

def _macos_app(tmp_path: Path, *extra: str) -> Path:
    """The files of the app after pruning, with the names of the real wheels and of python.org's Python."""
    frameworks = ("Python.framework/Versions/3.14/Python", "python3__dot__14/lib-dynload/_ssl.cpython-314-darwin.so",
                  "libssl.3.dylib", "libcrypto.3.dylib", "libzstd.1.dylib", "PySide6/QtCore.abi3.so",
                  "PySide6/libpyside6.abi3.6.12.dylib", "shiboken6/Shiboken.abi3.so",
                  "shiboken6/libshiboken6.abi3.6.12.dylib", "PySide6/Qt/lib/QtCore.framework/Versions/A/QtCore",
                  "PySide6/Qt/plugins/platforms/libqcocoa.dylib", "PySide6/Qt/plugins/styles/libqmacstyle.dylib")
    app = tmp_path / "CMD PartitionScout.app"
    for name in ("Contents/MacOS/cmd-partitionscout", *(f"Contents/Frameworks/{name}" for name in frameworks), *extra):
        (app / name).parent.mkdir(parents=True, exist_ok=True)
        (app / name).write_bytes(b"")
        (app / name).chmod(0o755)
    info = app / "Contents" / "Resources" / "pyside6_essentials-6.12.1.dist-info"
    info.mkdir(parents=True)
    (info / "METADATA").write_text(f"Version: {_data()['qt_version_of_third_party_text']}\n", encoding="utf-8")
    return app


# Windows knows no executable bit; there the programs without an ending would not be found.
needs_executable_bit = pytest.mark.skipif(sys.platform == "win32", reason="Windows kennt kein Ausführungsrecht")


@needs_executable_bit
def test_macos_app_is_covered_without_unused_patterns(tmp_path) -> None:
    result = inventory.check_folder(_macos_app(tmp_path), inventory.load(LICENSES / "inventory.json"), "macos")
    assert result.ok and result.uncovered == [] and result.unused_patterns == []
    assert result.files == 13


@needs_executable_bit
def test_unknown_macos_libraries_are_reported(tmp_path, capsys) -> None:
    app = _macos_app(tmp_path, "Contents/Frameworks/libncurses.6.dylib",
                     "Contents/Frameworks/Tcl.framework/Versions/9.0/Tcl")
    assert inventory.run_check(app, PROJECT_DIR, sys.stdout, sys.stderr, "macos") == 1
    errors = capsys.readouterr().err
    assert "libncurses.6.dylib" in errors and "Tcl.framework/Versions/9.0/Tcl" in errors


def test_missing_cocoa_plugin_is_reported(tmp_path) -> None:
    app = _macos_app(tmp_path)
    (app / "Contents/Frameworks/PySide6/Qt/plugins/platforms/libqcocoa.dylib").unlink()
    result = inventory.check_folder(app, inventory.load(LICENSES / "inventory.json"), "macos")
    assert result.missing_platforms == ["cocoa"] and not result.ok


@pytest.mark.parametrize(("platform_name", "system"), [
    ("linux", "linux"), ("win32", "windows"), ("darwin", "macos")])
def test_current_system_is_the_same_in_tool_and_application(monkeypatch, platform_name, system) -> None:
    from cmd_partitionscout import about_info

    monkeypatch.setattr(sys, "platform", platform_name)
    assert inventory.current_system() == about_info.package_system() == system
