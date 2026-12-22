"""Command line ``python -m tools.release`` (Spec 038, T009, T017, T018, T026, T028; Spec 039).

Only the parts that need neither PyInstaller nor the network; the real build
runs in the workflow and in the local probe build (quickstart.md).
"""

from __future__ import annotations

import json
import os
import sys
import tarfile
from pathlib import Path

import pytest

from tools.release import build, cli, inventory, notes, qt_notices
from tools.release.cli import ReleaseError

PROJECT_DIR = Path(__file__).resolve().parent.parent

pytestmark = pytest.mark.skipif(sys.version_info < (3, 11), reason="tomllib ab Python 3.11")
# AppImage and tar.gz are only built on Linux: symbolic links, executable bits, sh.
linux_package = pytest.mark.skipif(sys.platform == "win32", reason="Linux-Pakete entstehen nur unter Linux")


# --- version_pruefen and notizen (T009) ----------------------------------------

def test_matching_tag_passes() -> None:
    assert cli.check_tag("v0.1.0", "0.1.0") == []


@pytest.mark.parametrize(("tag", "version", "part"), [
    ("v0.2.0", "0.1.0", "passt nicht"),
    ("0.1.0", "0.1.0", "vMAJOR.MINOR.PATCH"),
    ("v0.1", "0.1", "MAJOR.MINOR.PATCH"),
])
def test_tag_that_does_not_fit_fails(tag, version, part) -> None:
    reasons = cli.check_tag(tag, version)
    assert reasons and any(part in reason for reason in reasons), reasons


def test_version_pruefen_uses_pyproject(capsys) -> None:
    tag = "v" + cli.project_version()
    assert cli.main(["version_pruefen", tag]) == 0
    assert cli.main(["version_pruefen", "v999.0.0"]) == 1
    assert "passt nicht" in capsys.readouterr().err


def test_release_notes(capsys) -> None:
    assert cli.main(["notizen", "0.1.0"]) == 0
    text = capsys.readouterr().out
    for part in ("CMD-PartitionScout-0.1.0-x86_64.AppImage", "CMD-PartitionScout-0.1.0-x86_64.tar.gz",
                 "CMD-PartitionScout-0.1.0-aarch64.AppImage", "CMD-PartitionScout-0.1.0-aarch64.tar.gz",
                 "chmod +x", "--appimage-extract-and-run", "tar -xzf", "install-menu-entry.sh", "--remove",
                 "uname -m", "glibc 2.35", "glibc 2.39", "Deutsch", "English", "README", "sha256sum -c SHA256SUMS"):
        assert part in text, part


@pytest.mark.parametrize(("machine", "probe", "appimage", "archive"), [
    ("x86_64", False, "CMD-PartitionScout-0.1.0-x86_64.AppImage", "CMD-PartitionScout-0.1.0-x86_64.tar.gz"),
    ("x86_64", True, "CMD-PartitionScout-0.1.0-probe-x86_64.AppImage",
     "CMD-PartitionScout-0.1.0-probe-x86_64.tar.gz"),
    ("aarch64", False, "CMD-PartitionScout-0.1.0-aarch64.AppImage", "CMD-PartitionScout-0.1.0-aarch64.tar.gz"),
    ("aarch64", True, "CMD-PartitionScout-0.1.0-probe-aarch64.AppImage",
     "CMD-PartitionScout-0.1.0-probe-aarch64.tar.gz"),
])
def test_package_names(machine, probe, appimage, archive) -> None:
    assert notes.appimage_name("0.1.0", machine, probe) == appimage
    assert notes.archive_name("0.1.0", machine, probe) == archive
    assert notes.archive_folder_name("0.1.0", machine, probe) == archive.removesuffix(".tar.gz")


def test_unknown_architecture_is_refused() -> None:
    assert [arch.machine for arch in notes.ARCHITECTURES] == ["x86_64", "aarch64"]
    with pytest.raises(ValueError, match="armv7l"):
        notes.architecture("armv7l")
    with pytest.raises(ValueError):
        notes.appimage_name("0.1.0", "armv7l")


# --- pure parts of bauen (T017) and the desktop entry (T018) --------------------


def test_qt_versions_come_from_the_lock_file() -> None:
    lock = (PROJECT_DIR / "requirements-lock.txt").read_text(encoding="utf-8")
    versions = build.pinned_versions(lock, build.QT_DISTRIBUTIONS)
    assert set(versions) == {"PySide6_Essentials", "shiboken6"}
    assert all(build.VERSION_LIKE.match(v) for v in versions.values()), versions


def test_pinned_versions_ignore_case_and_separators_and_report_missing() -> None:
    text = "# head\npyside6-essentials==6.12.1  # comment\nShiboken6==6.12.1\nother==1\n"
    assert build.pinned_versions(text, ("PySide6_Essentials", "shiboken6")) == {
        "PySide6_Essentials": "6.12.1", "shiboken6": "6.12.1"}
    with pytest.raises(ReleaseError, match="pyinstaller"):
        build.pinned_versions(text, ("pyinstaller",))


def test_build_requirements_pin_pyinstaller() -> None:
    text = (PROJECT_DIR / "packaging" / "requirements-build.txt").read_text(encoding="utf-8")
    assert set(build.pinned_versions(text, ("pyinstaller", "pyinstaller-hooks-contrib")))


def _frozen(tmp_path: Path) -> Path:
    frozen = tmp_path / "dist" / build.APP_NAME
    (frozen / "_internal").mkdir(parents=True)
    (frozen / build.APP_NAME).write_bytes(b"#!/bin/sh\n")
    (frozen / "_internal" / "libz.so.1").write_bytes(b"")
    return frozen


@linux_package
def test_appdir_layout(tmp_path) -> None:
    paths = build.Paths(PROJECT_DIR)
    appdir = tmp_path / "appdir"
    build.make_appdir(_frozen(tmp_path), appdir, paths.desktop, paths.icons)
    assert (appdir / "AppRun").is_symlink()
    assert (appdir / "AppRun").resolve() == (appdir / "usr/lib/cmd-partitionscout/cmd-partitionscout").resolve()
    assert (appdir / "usr/lib/cmd-partitionscout/_internal/libz.so.1").exists()
    assert (appdir / "cmd-partitionscout.desktop").exists()
    assert (appdir / "usr/share/applications/cmd-partitionscout.desktop").exists()
    assert (appdir / ".DirIcon").resolve() == (appdir / "cmd-partitionscout.png").resolve()
    for size in build.ICON_SIZES:
        assert (appdir / f"usr/share/icons/hicolor/{size}x{size}/apps/cmd-partitionscout.png").exists()
    assert (appdir / "usr/share/icons/hicolor/scalable/apps/cmd-partitionscout.svg").exists()
    build.make_appdir(_frozen(tmp_path / "second"), appdir, paths.desktop, paths.icons)   # rebuild replaces


def test_checksums_in_sha256sum_format(tmp_path) -> None:
    (tmp_path / "b.AppImage").write_bytes(b"abc")
    (tmp_path / "a.txt").write_bytes(b"")
    target = build.write_checksums(tmp_path)
    assert target.read_text(encoding="utf-8") == (
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  a.txt\n"
        "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad  b.AppImage\n")
    build.write_checksums(tmp_path)   # SHA256SUMS does not list itself
    assert "SHA256SUMS" not in target.read_text(encoding="utf-8")


def test_fetch_checks_the_checksum(tmp_path) -> None:
    good = build.Download("tool", "https://example.invalid/tool", build.hashlib.sha256(b"tool").hexdigest())
    (tmp_path / "tool").write_bytes(b"tool")
    assert build.fetch(good, tmp_path, sys.stdout) == tmp_path / "tool"
    bad = build.Download("tool", "https://example.invalid/tool", "0" * 64)
    with pytest.raises(ReleaseError, match="Prüfsumme"):
        build.fetch(bad, tmp_path, sys.stdout)
    assert not (tmp_path / "tool").exists()   # a wrong file is deleted


def test_downloads_are_pinned() -> None:
    for tool, runtime in build.TOOLS.values():
        for download in (tool, runtime):
            assert "/continuous/" not in download.url and len(download.sha256) == 64


@pytest.mark.parametrize("machine", ["x86_64", "aarch64"])
def test_tools_per_architecture(machine) -> None:
    tool, runtime = build.tools_for(machine)
    for download in (tool, runtime):
        assert download.name.endswith(machine) or download.name.endswith(f"{machine}.AppImage")
        assert download.url.endswith(machine) or download.url.endswith(f"{machine}.AppImage")
    assert set(build.TOOLS) == {arch.machine for arch in notes.ARCHITECTURES}


def test_tools_for_unknown_architecture() -> None:
    with pytest.raises(ReleaseError, match="riscv64"):
        build.tools_for("riscv64")


@linux_package
def test_appimagetool_gets_the_architecture(tmp_path) -> None:
    tool = tmp_path / "fake-appimagetool"
    tool.write_text('#!/bin/sh\nprintf "%s" "$ARCH" > "$(dirname "$0")/arch.txt"\n', encoding="utf-8")
    tool.chmod(0o755)
    build.make_appimage(tmp_path / "appdir", tmp_path / "out" / "x.AppImage", tool, tmp_path / "runtime", "aarch64")
    assert (tmp_path / "arch.txt").read_text(encoding="utf-8") == "aarch64"


# --- tar.gz (Spec 039 T009) and pruefsummen (T015) ------------------------------

def _archive(tmp_path: Path, name: str = "CMD-PartitionScout-0.1.0-probe-aarch64.tar.gz") -> Path:
    paths = build.Paths(PROJECT_DIR)
    frozen = _frozen(tmp_path)
    (frozen / "_internal" / "libz.so").symlink_to("libz.so.1")
    (frozen / build.APP_NAME).chmod(0o755)
    return build.make_archive(frozen, tmp_path / "release" / name, desktop=paths.desktop, icons=paths.icons,
                              script=paths.menu_script, readme=paths.archive_readme)


@linux_package
def test_archive_layout(tmp_path) -> None:
    target = _archive(tmp_path)
    top = "CMD-PartitionScout-0.1.0-probe-aarch64"
    with tarfile.open(target) as archive:
        members = {member.name: member for member in archive.getmembers()}
    assert all(name == top or name.startswith(top + "/") for name in members)
    assert not any(name.startswith("/") or ".." in name.split("/") for name in members)
    expected = [f"{top}/{build.APP_NAME}", f"{top}/_internal/libz.so.1", f"{top}/install-menu-entry.sh",
                f"{top}/README.txt", f"{top}/share/applications/cmd-partitionscout.desktop",
                f"{top}/share/icons/hicolor/scalable/apps/cmd-partitionscout.svg"]
    expected += [f"{top}/share/icons/hicolor/{n}x{n}/apps/cmd-partitionscout.png" for n in build.ICON_SIZES]
    for name in expected:
        assert name in members, name
    assert members[f"{top}/{build.APP_NAME}"].mode & 0o777 == 0o755
    assert members[f"{top}/install-menu-entry.sh"].mode & 0o777 == 0o755
    link = members[f"{top}/_internal/libz.so"]
    assert link.issym() and link.linkname == "libz.so.1"
    for member in members.values():
        assert (member.uid, member.gid, member.uname, member.gname) == (0, 0, "", "")
        assert member.mode & 0o022 == 0, member.name
    assert not any(path.name.startswith(".") for path in target.parent.iterdir()), "staging folder left behind"


@linux_package
def test_archive_without_extras_is_the_pyinstaller_folder(tmp_path) -> None:
    target = _archive(tmp_path)
    with tarfile.open(target) as archive:
        names = {member.name.split("/", 1)[1] for member in archive.getmembers() if "/" in member.name}
    extras = {"install-menu-entry.sh", "README.txt"}
    rest = {name for name in names if name not in extras and not name.startswith("share")}
    assert rest == {build.APP_NAME, "_internal", "_internal/libz.so.1", "_internal/libz.so"}


def test_build_writes_no_checksums() -> None:
    import inspect

    assert "write_checksums" not in inspect.getsource(build.build)


def test_pruefsummen_command(tmp_path, capsys) -> None:
    (tmp_path / "a.AppImage").write_bytes(b"abc")
    (tmp_path / "a.tar.gz").write_bytes(b"")
    assert cli.main(["pruefsummen", str(tmp_path)]) == 0
    lines = (tmp_path / "SHA256SUMS").read_text(encoding="utf-8").splitlines()
    assert [line.split("  ")[1] for line in lines] == ["a.AppImage", "a.tar.gz"]
    assert "2 Prüfsummen" in capsys.readouterr().out
    assert cli.main(["pruefsummen", str(tmp_path)]) == 0   # again: SHA256SUMS does not count itself
    assert len((tmp_path / "SHA256SUMS").read_text(encoding="utf-8").splitlines()) == 2


@pytest.mark.parametrize("make", [False, True])
def test_pruefsummen_without_files_fails(tmp_path, capsys, make) -> None:
    folder = tmp_path / "release"
    if make:
        folder.mkdir()
    assert cli.main(["pruefsummen", str(folder)]) == 1
    assert "keine Dateien" in capsys.readouterr().err


def test_desktop_entry_matches_the_desktop_name() -> None:
    from cmd_partitionscout.app_icon import DESKTOP_FILE_NAME

    path = build.Paths(PROJECT_DIR).desktop
    assert path.stem == DESKTOP_FILE_NAME
    entries = dict(line.split("=", 1) for line in path.read_text(encoding="utf-8").splitlines() if "=" in line)
    assert entries["Name"] == "CMD PartitionScout"
    assert entries["Exec"] == "cmd-partitionscout" and entries["Icon"] == DESKTOP_FILE_NAME
    assert entries["Type"] == "Application" and entries["Categories"]
    assert entries["Comment"] and entries["Comment[en]"]


# --- bestand_pruefen (T026) ---------------------------------------------------



def _package(tmp_path: Path, files: tuple[str, ...], qt_version: str | None = "6.12.1",
             platforms: tuple[str, ...] = ("libqxcb.so", "libqwayland.so")) -> Path:
    folder = tmp_path / "pkg"
    for name in files:
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_bytes(b"")
    plugin_dir = folder / inventory.PLATFORMS_DIR
    plugin_dir.mkdir(parents=True, exist_ok=True)
    for name in platforms:
        (plugin_dir / name).write_bytes(b"")
    if qt_version:
        info = folder / "_internal" / f"pyside6_essentials-{qt_version}.dist-info"
        info.mkdir(parents=True)
        (info / "METADATA").write_text(f"Name: PySide6_Essentials\nVersion: {qt_version}\n", encoding="utf-8")
    return folder


def _inventory(*patterns: str) -> inventory.Inventory:
    entry = inventory.InventoryEntry("X", "1", "MIT", "https://x", "x.txt",
                                     (*patterns, "_internal/PySide6/Qt/plugins/**/*.so"), True)
    return inventory.Inventory("6.12.1", (entry,))


def test_everything_covered(tmp_path) -> None:
    folder = _package(tmp_path, ("_internal/libz.so.1", "_internal/python3.14/lib-dynload/_ssl.so"))
    result = inventory.check_folder(folder, _inventory("_internal/libz.so*", "_internal/python3*/lib-dynload/*.so"))
    assert result.ok and result.files == 4 and result.unused_patterns == []


def test_uncovered_library_is_reported(tmp_path) -> None:
    folder = _package(tmp_path, ("_internal/libz.so.1", "_internal/libnew.so.2"))
    result = inventory.check_folder(folder, _inventory("_internal/libz.so*", "_internal/libold.so*"))
    assert result.uncovered == ["_internal/libnew.so.2"] and not result.ok
    assert result.unused_patterns == ["_internal/libold.so*"]   # only a hint


def test_qt_version_from_metadata_or_file_name(tmp_path) -> None:
    folder = _package(tmp_path, (), qt_version="6.12.2")
    assert "6.12.2" in (inventory.check_folder(folder, _inventory()).qt_mismatch or "")
    folder = _package(tmp_path / "b", ("_internal/PySide6/Qt/lib/libQt6Core.so.6.12.1",), qt_version=None)
    assert inventory.qt_version_in(folder) == "6.12.1"
    folder = _package(tmp_path / "c", (), qt_version=None)
    assert inventory.check_folder(folder, _inventory()).qt_mismatch == "Qt-Version im Paket nicht ermittelbar."


@pytest.mark.parametrize(("platforms", "missing"), [
    (("libqxcb.so",), ["wayland"]), (("libqwayland.so",), ["xcb"]), ((), ["xcb", "wayland"]),
])
def test_missing_platform_plugins(tmp_path, platforms, missing) -> None:
    folder = _package(tmp_path, (), platforms=platforms)
    result = inventory.check_folder(folder, _inventory())
    assert result.missing_platforms == missing and not result.ok


def test_glob_patterns() -> None:
    assert inventory.glob_regex("_internal/**/*.so").match("_internal/a/b/c.so")
    assert inventory.glob_regex("_internal/**/*.so").match("_internal/c.so")
    assert not inventory.glob_regex("_internal/*.so").match("_internal/a/c.so")
    assert inventory.glob_regex("libpcre2-?.so*").match("libpcre2-8.so.0")


def test_run_check_on_the_project_inventory(tmp_path, capsys) -> None:
    data = json.loads((PROJECT_DIR / inventory.INVENTORY).read_text(encoding="utf-8"))
    files = ["_internal/libz.so.1"]
    folder = _package(tmp_path, tuple(files), qt_version=data["qt_version_of_third_party_text"])
    assert inventory.run_check(folder, PROJECT_DIR, sys.stdout, sys.stderr) == 0
    assert "alle abgedeckt" in capsys.readouterr().out
    (folder / "_internal" / "libunknown.so.1").write_bytes(b"")
    assert inventory.run_check(folder, PROJECT_DIR, sys.stdout, sys.stderr) == 1
    assert "libunknown.so.1" in capsys.readouterr().err


@linux_package
def test_inventory_covers_the_archive_extras(tmp_path) -> None:
    data = json.loads((PROJECT_DIR / inventory.INVENTORY).read_text(encoding="utf-8"))
    folder = _package(tmp_path, ("_internal/libz.so.1", "README.txt"), qt_version=data["qt_version_of_third_party_text"])
    script = folder / "install-menu-entry.sh"
    script.write_bytes(b"#!/bin/sh\n")
    os.chmod(script, 0o755)
    result = inventory.check_folder(folder, inventory.load(PROJECT_DIR / inventory.INVENTORY))
    assert result.uncovered == [] and result.ok


def test_run_check_annotates_on_github(tmp_path, capsys, monkeypatch) -> None:
    data = json.loads((PROJECT_DIR / inventory.INVENTORY).read_text(encoding="utf-8"))
    folder = _package(tmp_path, ("_internal/libunknown.so.1",), qt_version=data["qt_version_of_third_party_text"])
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    assert inventory.run_check(folder, PROJECT_DIR, sys.stdout, sys.stderr) == 1
    out = capsys.readouterr().out
    assert "::error title=Bestandsliste::ohne Eintrag: _internal/libunknown.so.1" in out
    monkeypatch.delenv("GITHUB_ACTIONS")
    assert inventory.run_check(folder, PROJECT_DIR, sys.stdout, sys.stderr) == 1
    assert "::error" not in capsys.readouterr().out


# --- qt_hinweise (T028) ----------------------------------------------------------



def _qt_sources(tmp_path: Path) -> Path:
    base = tmp_path / "qt"
    for module, data in (
        ("qtbase", [{"Id": "zlib", "Name": "zlib", "Version": "1.3", "License": "zlib License", "LicenseId": "Zlib",
                     "Homepage": "https://zlib.net", "Copyright": ["(C) Jean-loup Gailly", "Mark Adler"]},
                    {"Id": "tool", "Name": "Build tool", "QtParts": ["tools"], "LicenseId": "MIT"}]),
        ("qtsvg", {"Id": "x", "Name": "A component", "Version": "2", "License": "MIT or BSD",
                   "LicenseId": "MIT OR BSD-3-Clause", "Copyright": "Copyright A\nCopyright B", "QtParts": ["libs"]}),
    ):
        folder = base / f"{module}-everywhere-src-6.12.1"
        (folder / "src" / "3rdparty").mkdir(parents=True)
        (folder / "src" / "3rdparty" / "qt_attribution.json").write_text(json.dumps(data), encoding="utf-8")
        (folder / "LICENSES").mkdir()
        for name in ("Zlib", "MIT", "BSD-3-Clause"):
            (folder / "LICENSES" / f"{name}.txt").write_text(f"Text of {name}\n", encoding="utf-8")
    return base


def test_qt_notices_from_attribution_files(tmp_path) -> None:
    version, items, texts = qt_notices.collect(_qt_sources(tmp_path))
    assert version == "6.12.1"
    assert [item.name for item in items] == ["A component", "zlib"]   # sorted, tools left out
    text = qt_notices.render(version, items, texts, ["qtbase", "qtsvg"])
    assert qt_notices.header_version(text) == "6.12.1"
    assert "== zlib 1.3" in text and "(C) Jean-loup Gailly" in text and "Copyright B" in text
    assert text.count("--- MIT ---") == 1 and "--- BSD-3-Clause ---" in text and "--- Zlib ---" in text


def test_license_ids_of_expressions() -> None:
    assert qt_notices.license_ids("MIT AND (BSD-3-Clause OR GPL-2.0-only)") == ["MIT", "BSD-3-Clause", "GPL-2.0-only"]
    assert qt_notices.license_ids("GPL-2.0-or-later WITH Linux-syscall-note") == [
        "GPL-2.0-or-later", "Linux-syscall-note"]


def test_missing_license_text_is_an_error(tmp_path) -> None:
    sources = _qt_sources(tmp_path)
    for path in sources.rglob("MIT.txt"):
        path.unlink()
    version, items, texts = qt_notices.collect(sources)
    with pytest.raises(ReleaseError, match="MIT"):
        qt_notices.render(version, items, texts, ["qtbase"])


def test_sources_of_different_versions_are_refused(tmp_path) -> None:
    sources = _qt_sources(tmp_path)
    (sources / "qtsvg-everywhere-src-6.12.1").rename(sources / "qtsvg-everywhere-src-6.12.2")
    with pytest.raises(ReleaseError, match="verschiedene Versionen"):
        qt_notices.source_modules(sources)
