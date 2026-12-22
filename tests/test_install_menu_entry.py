"""The script that adds the archive to the application menu (Spec 039, T008; contracts/archive.md).

The script runs with ``sh`` in a copy of an archive folder below ``tmp_path``;
HOME and XDG_DATA_HOME point to ``tmp_path`` too, so the real user folder is
never touched.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from tools.release import build

PROJECT_DIR = Path(__file__).resolve().parent.parent
PATHS = build.Paths(PROJECT_DIR)

pytestmark = pytest.mark.skipif(not sys.platform.startswith("linux") or shutil.which("sh") is None,
                                reason="Skript nur für Linux")


def _folder(parent: Path, name: str = "mit Leerzeichen $x") -> Path:
    """An archive folder with a stand-in program, the template, icons and the script."""
    folder = parent / name
    folder.mkdir(parents=True)
    program = folder / build.APP_NAME
    program.write_text("#!/bin/sh\n", encoding="utf-8")
    program.chmod(0o755)
    shutil.copy2(PATHS.menu_script, folder / PATHS.menu_script.name)
    build.write_share(folder / "share", PATHS.desktop, PATHS.icons)
    return folder


# Programs the script calls; the test PATH holds only these, so the optional cache
# tools (update-desktop-database, gtk-update-icon-cache) are missing unless a test adds them.
TOOLS = ("sh", "dirname", "sed", "mkdir", "cp", "mv", "rm")


def _bin(home: Path) -> Path:
    folder = home / "bin"
    if not folder.exists():
        folder.mkdir()
        for name in TOOLS:
            found = shutil.which(name)
            assert found, name
            (folder / name).symlink_to(found)
    return folder


def _run(folder: Path, *args: str, home: Path, data: Path | None = None, lang: str = "C",
         extra: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    env = {"HOME": str(home), "PATH": str(_bin(home)), "LANG": lang}
    if data is not None:
        env["XDG_DATA_HOME"] = str(data)
    env.update(extra or {})
    return subprocess.run([str(_bin(home) / "sh"), str(folder / PATHS.menu_script.name), *args], env=env,
                          capture_output=True, text=True, check=False)


def _entry(data: Path) -> dict[str, str]:
    text = (data / "applications" / "cmd-partitionscout.desktop").read_text(encoding="utf-8")
    return dict(line.split("=", 1) for line in text.splitlines() if "=" in line)


def _files(data: Path) -> list[str]:
    return sorted(path.relative_to(data).as_posix() for path in data.rglob("*") if path.is_file())


def test_install_creates_entry_and_icons(tmp_path) -> None:
    folder, data = _folder(tmp_path), tmp_path / "data"
    result = _run(folder, home=tmp_path, data=data)
    assert result.returncode == 0, result.stderr
    entry = _entry(data)
    # Desktop Entry Specification: "$" inside a quoted argument gets a backslash, written twice.
    expected = str(folder / build.APP_NAME).replace("$", "\\\\$")
    assert entry["Exec"] == f'"{expected}"'
    assert entry["TryExec"] == str(folder / build.APP_NAME)
    template = dict(line.split("=", 1) for line in PATHS.desktop.read_text(encoding="utf-8").splitlines()
                    if "=" in line)
    for key, value in template.items():
        if key != "Exec":
            assert entry[key] == value, key
    icons = [f"icons/hicolor/{n}x{n}/apps/cmd-partitionscout.png" for n in build.ICON_SIZES]
    icons.append("icons/hicolor/scalable/apps/cmd-partitionscout.svg")
    assert _files(data) == sorted(["applications/cmd-partitionscout.desktop", *icons])
    assert "--remove" in result.stdout


@pytest.mark.parametrize(("character", "written"), [
    ('"', '\\\\"'), ("`", "\\\\`"), ("\\", "\\\\\\\\"), ("%", "%%"),
])
def test_exec_path_is_escaped(tmp_path, character, written) -> None:
    folder, data = _folder(tmp_path, f"a{character}b"), tmp_path / "data"
    assert _run(folder, home=tmp_path, data=data).returncode == 0
    assert _entry(data)["Exec"] == f'"{tmp_path}/a{written}b/{build.APP_NAME}"'


def test_second_run_replaces_and_moved_folder_updates(tmp_path) -> None:
    folder, data = _folder(tmp_path / "one"), tmp_path / "data"
    assert _run(folder, home=tmp_path, data=data).returncode == 0
    assert _run(folder, home=tmp_path, data=data).returncode == 0
    before = _files(data)
    moved = tmp_path / "two" / "moved"
    moved.parent.mkdir()
    folder.rename(moved)
    assert _run(moved, home=tmp_path, data=data).returncode == 0
    assert _files(data) == before
    assert _entry(data)["TryExec"] == str(moved / build.APP_NAME)


def test_remove_deletes_exactly_its_files(tmp_path) -> None:
    folder, data = _folder(tmp_path), tmp_path / "data"
    other = data / "applications" / "other.desktop"
    other.parent.mkdir(parents=True)
    other.write_text("[Desktop Entry]\n", encoding="utf-8")
    assert _run(folder, home=tmp_path, data=data).returncode == 0
    result = _run(folder, "--remove", home=tmp_path, data=data)
    assert result.returncode == 0, result.stderr
    assert _files(data) == ["applications/other.desktop"]
    assert _run(folder, "--remove", home=tmp_path, data=data).returncode == 0   # nothing left: still fine


def test_cache_tools_are_called_when_present(tmp_path) -> None:
    folder, data = _folder(tmp_path), tmp_path / "data"
    log = tmp_path / "calls.txt"
    for name in ("update-desktop-database", "gtk-update-icon-cache"):
        tool = _bin(tmp_path) / name
        tool.write_text(f'#!/bin/sh\nprintf "%s %s\\n" "{name}" "$*" >> "{log}"\nexit 3\n', encoding="utf-8")
        tool.chmod(0o755)
    assert _run(folder, home=tmp_path, data=data).returncode == 0   # their failure is ignored
    calls = log.read_text(encoding="utf-8").splitlines()
    assert calls == [f"update-desktop-database {data}/applications",
                     f"gtk-update-icon-cache -q -t {data}/icons/hicolor"]


def test_default_data_folder_is_below_home(tmp_path) -> None:
    folder = _folder(tmp_path)
    assert _run(folder, home=tmp_path).returncode == 0
    assert (tmp_path / ".local/share/applications/cmd-partitionscout.desktop").is_file()


@pytest.mark.parametrize(("env", "german"), [
    ({"LANG": "de_DE.UTF-8"}, True),
    ({"LANG": "C"}, False),
    ({"LANG": "de_DE.UTF-8", "LC_ALL": "en_US.UTF-8"}, False),
    ({"LANG": "C", "LC_MESSAGES": "de_AT.UTF-8"}, True),
])
def test_language_follows_the_system(tmp_path, env, german) -> None:
    folder = _folder(tmp_path)
    result = _run(folder, home=tmp_path, data=tmp_path / "data", lang=env.pop("LANG"), extra=env)
    assert result.returncode == 0
    assert ("Startmenü" in result.stdout) is german
    assert ("application menu" in result.stdout) is not german


def test_help_and_wrong_options(tmp_path) -> None:
    folder = _folder(tmp_path)
    help_result = _run(folder, "--help", home=tmp_path, data=tmp_path / "data")
    assert help_result.returncode == 0 and "--remove" in help_result.stdout
    assert not (tmp_path / "data").exists()
    for args in (("--wrong",), ("--remove", "--help")):
        result = _run(folder, *args, home=tmp_path, data=tmp_path / "data")
        assert result.returncode == 2 and "--remove" in result.stderr


def test_missing_template_or_program_fails(tmp_path) -> None:
    folder = _folder(tmp_path)
    (folder / "share" / "applications" / "cmd-partitionscout.desktop").unlink()
    result = _run(folder, home=tmp_path, data=tmp_path / "data")
    assert result.returncode == 1 and "Error" in result.stderr
    folder = _folder(tmp_path / "b")
    os.chmod(folder / build.APP_NAME, 0o644)
    assert _run(folder, home=tmp_path, data=tmp_path / "data").returncode == 1


def test_script_is_executable_in_the_repository() -> None:
    assert os.access(PATHS.menu_script, os.X_OK)
