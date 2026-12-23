"""Command line ``python -m tools.release`` (Spec 038, T009, T017, T018, T026, T028; Spec 039).

Only the parts that need neither PyInstaller nor the network; the real build
runs in the workflow and in the local probe build (quickstart.md).
"""

from __future__ import annotations

import json
import os
import sys
import tarfile
import zipfile
from pathlib import Path

import pytest

from tools.release import build, cli, inventory, macos, notes, qt_notices, windows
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


@pytest.mark.parametrize("language", [0, 1])
def test_release_notes_explain_windows_in_both_languages(language) -> None:
    """Spec 040 FR-015: the files, minimum versions, start, missing signature, checksum."""
    text = notes.release_notes("0.1.0").split("\n---\n")[language]
    files = [notes.zip_name("0.1.0", target.arch) for target in notes.targets(notes.WINDOWS)]
    for target in notes.targets(notes.LINUX):
        files += [notes.appimage_name("0.1.0", target.arch), notes.archive_name("0.1.0", target.arch)]
    files += [notes.dmg_name("0.1.0", target.arch) for target in notes.targets(notes.MACOS)]
    assert len(files) == 8
    for name in files:
        assert text.count(f"| `{name}` |") == 1, name
    own = [("Alle extrahieren", "nicht digital signiert", "Der Computer wurde durch\nWindows geschützt",
            "Weitere Informationen", "Trotzdem ausführen", "Systemtyp", "1809 oder neuer"),
           ("Extract All", "not digitally signed", "Windows protected your PC", "More info", "Run anyway",
            "System type", "1809 or later")][language]
    for part in (*own, "cmd-partitionscout.exe", "certutil -hashfile", "SHA256SUMS", "Windows ARM64: Windows 11"):
        assert part in text, part


@pytest.mark.parametrize("language", [0, 1])
def test_release_notes_explain_macos_in_both_languages(language) -> None:
    """Spec 042 FR-016: choice of the file, minimum version, first start, checksum, not tested by hand."""
    text = notes.release_notes("0.1.0").split("\n---\n")[language]
    own = [("nicht von Apple beglaubigt", "Systemeinstellungen", "Datenschutz & Sicherheit", "Dennoch öffnen",
            "Über diesen Mac", "macOS 14.4 oder neuer", notes.UNTESTED_DE),
           ("not notarized by Apple", "System Settings", "Privacy & Security", "Open Anyway", "About This Mac",
            "macOS 14.4 or later", notes.UNTESTED_EN)][language]
    for part in (*own, "shasum -a 256", "`macos-arm64`", "`macos-x64`", "/issues"):
        assert part in text, part
    assert "spctl" not in text and "xattr" not in text, "kein Rat, den Schutz abzuschalten"


@pytest.mark.parametrize(("name", "untested"), [("README.md", notes.UNTESTED_EN), ("README.de.md", notes.UNTESTED_DE)])
def test_readme_has_the_same_note_about_the_missing_test(name, untested) -> None:
    assert untested.split(" [")[0] in (PROJECT_DIR / name).read_text(encoding="utf-8")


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
    with pytest.raises(ValueError, match="armv7l"):
        notes.find_target("linux", "armv7l")
    with pytest.raises(ValueError):
        notes.appimage_name("0.1.0", "armv7l")
    with pytest.raises(ValueError):
        notes.zip_name("0.1.0", "x86_64")       # a Linux architecture


def test_the_six_targets() -> None:
    assert [(target.system, target.arch, target.formats) for target in notes.TARGETS] == [
        ("linux", "x86_64", ("AppImage", "tar.gz")), ("linux", "aarch64", ("AppImage", "tar.gz")),
        ("windows", "x64", ("ZIP",)), ("windows", "arm64", ("ZIP",)),
        ("macos", "x64", ("DMG",)), ("macos", "arm64", ("DMG",))]
    assert all(target.min_system_de and target.min_system_en for target in notes.TARGETS)


@pytest.mark.parametrize(("arch", "probe", "name"), [
    ("x64", False, "CMD-PartitionScout-0.1.0-windows-x64.zip"),
    ("x64", True, "CMD-PartitionScout-0.1.0-probe-windows-x64.zip"),
    ("arm64", False, "CMD-PartitionScout-0.1.0-windows-arm64.zip"),
    ("arm64", True, "CMD-PartitionScout-0.1.0-probe-windows-arm64.zip"),
])
def test_windows_package_names(arch, probe, name) -> None:
    assert notes.zip_name("0.1.0", arch, probe) == name


@pytest.mark.parametrize(("arch", "probe", "name"), [
    ("x64", False, "CMD-PartitionScout-0.1.0-macos-x64.dmg"),
    ("arm64", True, "CMD-PartitionScout-0.1.0-probe-macos-arm64.dmg"),
])
def test_macos_package_names(arch, probe, name) -> None:
    assert notes.dmg_name("0.1.0", arch, probe) == name


@pytest.mark.parametrize(("machine", "arch"), [("x86_64", "x64"), ("arm64", "arm64")])
def test_macos_target(monkeypatch, machine, arch) -> None:
    monkeypatch.setattr(notes.sys, "platform", "darwin")
    monkeypatch.setattr(notes.platform, "machine", lambda: machine)
    assert notes.current_target() == notes.find_target("macos", arch)
    assert f"macOS {macos.MIN_MACOS}" in notes.current_target().min_system_de


@pytest.mark.parametrize(("platform_name", "machine", "expected"), [
    ("win-amd64", "ARM64", ("windows", "x64")),     # x64 Python under emulation on an ARM computer
    ("win-arm64", "ARM64", ("windows", "arm64")),
])
def test_windows_architecture_is_the_one_of_python(monkeypatch, platform_name, machine, expected) -> None:
    monkeypatch.setattr(notes.sys, "platform", "win32")
    monkeypatch.setattr(notes.sysconfig, "get_platform", lambda: platform_name)
    monkeypatch.setattr(notes.platform, "machine", lambda: machine)
    target = notes.current_target()
    assert (target.system, target.arch) == expected


def test_linux_target_and_unsupported_systems(monkeypatch) -> None:
    monkeypatch.setattr(notes.sys, "platform", "linux")
    monkeypatch.setattr(notes.platform, "machine", lambda: "aarch64")
    assert notes.current_target() == notes.find_target("linux", "aarch64")
    monkeypatch.setattr(notes.sys, "platform", "freebsd14")
    with pytest.raises(ReleaseError, match="freebsd14/aarch64.*nicht unterstützt"):
        build.build(PROJECT_DIR, install=False, probe=True, out=sys.stdout)
    monkeypatch.setattr(notes.sys, "platform", "win32")
    monkeypatch.setattr(notes.sysconfig, "get_platform", lambda: "win32")
    with pytest.raises(ReleaseError, match="windows/win32"):
        build.build(PROJECT_DIR, install=False, probe=True, out=sys.stdout)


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
    assert set(build.TOOLS) == {target.arch for target in notes.targets(notes.LINUX)}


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

    for function in (build.build, build._build_linux, build._build_windows, build._build_macos):
        assert "write_checksums" not in inspect.getsource(function)


# --- Windows ZIP (Spec 040 T012, contracts/windows-package.md) -------------------

def _windows_frozen(tmp_path: Path) -> Path:
    frozen = tmp_path / "dist" / build.APP_NAME
    (frozen / "_internal" / "PySide6").mkdir(parents=True)
    (frozen / f"{build.APP_NAME}.exe").write_bytes(b"MZ")
    (frozen / "_internal" / "PySide6" / "Qt6Core.dll").write_bytes(b"MZ core")
    return frozen


def test_zip_layout(tmp_path) -> None:
    readme = build.Paths(PROJECT_DIR).windows_readme
    target = windows.make_zip(_windows_frozen(tmp_path), tmp_path / "release" / notes.zip_name("0.1.0", "x64"), readme)
    top = "CMD-PartitionScout-0.1.0-windows-x64"
    with zipfile.ZipFile(target) as archive:
        assert archive.namelist() == [f"{top}/README.txt", f"{top}/_internal/PySide6/Qt6Core.dll",
                                      f"{top}/cmd-partitionscout.exe"]
        assert archive.read(f"{top}/README.txt") == readme.read_bytes()
        assert archive.read(f"{top}/_internal/PySide6/Qt6Core.dll") == b"MZ core"
        assert archive.testzip() is None
    assert [path.name for path in target.parent.iterdir()] == [target.name]


def test_zip_refuses_long_paths(tmp_path) -> None:
    frozen = _windows_frozen(tmp_path)
    (frozen / ("x" * 130)).write_bytes(b"")
    target = tmp_path / notes.zip_name("0.1.0", "x64")
    with pytest.raises(ReleaseError, match="160 Zeichen"):
        windows.make_zip(frozen, target, build.Paths(PROJECT_DIR).windows_readme)
    assert not target.exists()


@pytest.mark.parametrize("parts", [
    ("Alle extrahieren", "Extract All"), ("cmd-partitionscout.exe",), ("Trotzdem ausführen", "Run anyway"),
    ("nicht digital signiert", "not digitally signed"), ("certutil -hashfile", "SHA256SUMS"),
    ("1809", "Windows 11"), ("Ordner löschen", "delete the folder"), ("VICE",),
])
def test_windows_readme_names_everything(parts) -> None:
    text = build.Paths(PROJECT_DIR).windows_readme.read_text(encoding="utf-8")
    for part in parts:
        assert part in text, part


def test_windows_build_stops_for_the_wrong_architecture(tmp_path, monkeypatch) -> None:
    paths = build.Paths(tmp_path)
    monkeypatch.setattr(build, "_run_pyinstaller", lambda paths, out: None)
    monkeypatch.setattr(windows.pe, "architecture", lambda path: "x64")
    paths.release.mkdir(parents=True)
    (paths.release / "old.zip").write_bytes(b"")
    with pytest.raises(ReleaseError, match="für x64 gebaut.*für arm64"):
        build._build_windows(paths, "0.1.0", "arm64", True, sys.stdout)
    (paths.frozen).mkdir(parents=True)
    (paths.frozen / "cmd-partitionscout.exe").write_bytes(b"MZ")
    paths.windows_readme.parent.mkdir(parents=True)
    paths.windows_readme.write_text("x", encoding="utf-8")
    packages = build._build_windows(paths, "0.1.0", "x64", True, sys.stdout)
    assert [path.name for path in packages] == ["CMD-PartitionScout-0.1.0-probe-windows-x64.zip"]
    assert list(paths.release.iterdir()) == packages     # older packages are gone


# --- macOS DMG (Spec 042 T005, contracts/macos-package.md) -------------------------

# Links and executable bits as in the app; the other systems of the tests have both.
unix_only = pytest.mark.skipif(sys.platform == "win32", reason="Windows legt symbolische Links nur mit Sonderrecht an")


def _fake_hdiutil(monkeypatch, codes: list[int]) -> list[list[str]]:
    """Stands in for hdiutil: records the calls and lists the staging folder in the target."""
    calls: list[list[str]] = []

    def run(command: list[str], check: bool):
        calls.append(command)
        code = codes[len(calls) - 1]
        folder = Path(command[command.index("-srcfolder") + 1])
        assert (folder / "Applications").readlink() == Path("/Applications")
        assert (folder / macos.APP_FOLDER / "Contents" / "link").is_symlink()
        if code == 0:
            names = sorted(path.name for path in folder.iterdir())
            Path(command[-1]).write_text("\n".join(names), encoding="utf-8")
        return build.subprocess.CompletedProcess(command, code)

    monkeypatch.setattr(macos.subprocess, "run", run)
    monkeypatch.setattr(macos.time, "sleep", lambda seconds: None)
    return calls


def _app(folder: Path) -> Path:
    contents = folder / macos.APP_FOLDER / "Contents"
    contents.mkdir(parents=True)
    (contents / "file").write_bytes(b"x")
    (contents / "link").symlink_to("file")
    return contents.parent


@unix_only
def test_dmg_layout_and_retries(tmp_path, monkeypatch) -> None:
    calls = _fake_hdiutil(monkeypatch, [1, 0])     # "Resource busy" once
    target = macos.make_dmg(_app(tmp_path), tmp_path / "release" / notes.dmg_name("0.1.0", "arm64"),
                            build.Paths(PROJECT_DIR).macos_readme)
    assert target.read_text(encoding="utf-8").splitlines() == ["Applications", macos.APP_FOLDER, "README.txt"]
    assert len(calls) == 2 and calls[0][:2] == ["hdiutil", "create"] and "UDZO" in calls[0]
    assert list(target.parent.iterdir()) == [target], "staging folder left behind"


@unix_only
def test_dmg_gives_up_after_several_attempts(tmp_path, monkeypatch) -> None:
    calls = _fake_hdiutil(monkeypatch, [1] * macos.DMG_ATTEMPTS)
    with pytest.raises(ReleaseError, match="hdiutil"):
        macos.make_dmg(_app(tmp_path), tmp_path / "release" / "x.dmg", build.Paths(PROJECT_DIR).macos_readme)
    assert len(calls) == macos.DMG_ATTEMPTS


@pytest.mark.parametrize("parts", [
    ("Applications",), ("Dennoch öffnen", "Open Anyway"), ("nicht von Apple beglaubigt", "not notarized by Apple"),
    ("shasum -a 256", "SHA256SUMS"), (f"macOS {macos.MIN_MACOS} oder neuer", f"macOS {macos.MIN_MACOS} or later"),
    ("in den Papierkorb legen", "move the app to the Trash"), ("Intel", "Apple Silicon"),
    ('codesign --force --deep --sign - "/Applications/CMD PartitionScout.app"',),
])
def test_macos_readme_names_everything(parts) -> None:
    text = build.Paths(PROJECT_DIR).macos_readme.read_text(encoding="utf-8")
    for part in parts:
        assert part in text, part


def test_spec_file_describes_the_app() -> None:
    """contracts/macos-package.md; the file itself only runs in PyInstaller."""
    text = build.Paths(PROJECT_DIR).spec.read_text(encoding="utf-8")
    for part in ("macos.prune_toc(a.binaries, a.datas)", "name=macos.APP_FOLDER", "macos.BUNDLE_IDENTIFIER",
                 '"LSMinimumSystemVersion": macos.MIN_MACOS', '"CFBundleDevelopmentRegion": "de"',
                 '"macos" / "app-icon.icns"', '"CFBundleVersion": version'):
        assert part in text, part
    compile(text, "cmd-partitionscout.spec", "exec")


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
    plugin_dir = folder / inventory.PLATFORMS_DIR["linux"]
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
                                     (*patterns, "_internal/PySide6/Qt/plugins/**/*.so"), True, ("linux",))
    return inventory.Inventory("6.12.1", (entry,))


def test_everything_covered(tmp_path) -> None:
    folder = _package(tmp_path, ("_internal/libz.so.1", "_internal/python3.14/lib-dynload/_ssl.so"))
    result = inventory.check_folder(folder, _inventory("_internal/libz.so*", "_internal/python3*/lib-dynload/*.so"),
                                    "linux")
    assert result.ok and result.files == 4 and result.unused_patterns == []


def test_uncovered_library_is_reported(tmp_path) -> None:
    folder = _package(tmp_path, ("_internal/libz.so.1", "_internal/libnew.so.2"))
    result = inventory.check_folder(folder, _inventory("_internal/libz.so*", "_internal/libold.so*"), "linux")
    assert result.uncovered == ["_internal/libnew.so.2"] and not result.ok
    assert result.unused_patterns == ["_internal/libold.so*"]   # only a hint


def test_qt_version_from_metadata_or_file_name(tmp_path) -> None:
    folder = _package(tmp_path, (), qt_version="6.12.2")
    assert "6.12.2" in (inventory.check_folder(folder, _inventory(), "linux").qt_mismatch or "")
    folder = _package(tmp_path / "b", ("_internal/PySide6/Qt/lib/libQt6Core.so.6.12.1",), qt_version=None)
    assert inventory.qt_version_in(folder) == "6.12.1"
    folder = _package(tmp_path / "c", (), qt_version=None)
    assert inventory.check_folder(folder, _inventory(), "linux").qt_mismatch == "Qt-Version im Paket nicht ermittelbar."


@pytest.mark.parametrize(("platforms", "missing"), [
    (("libqxcb.so",), ["wayland"]), (("libqwayland.so",), ["xcb"]), ((), ["xcb", "wayland"]),
])
def test_missing_platform_plugins(tmp_path, platforms, missing) -> None:
    folder = _package(tmp_path, (), platforms=platforms)
    result = inventory.check_folder(folder, _inventory(), "linux")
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
    assert inventory.run_check(folder, PROJECT_DIR, sys.stdout, sys.stderr, "linux") == 0
    assert "alle abgedeckt" in capsys.readouterr().out
    (folder / "_internal" / "libunknown.so.1").write_bytes(b"")
    assert inventory.run_check(folder, PROJECT_DIR, sys.stdout, sys.stderr, "linux") == 1
    assert "libunknown.so.1" in capsys.readouterr().err


@linux_package
def test_inventory_covers_the_archive_extras(tmp_path) -> None:
    data = json.loads((PROJECT_DIR / inventory.INVENTORY).read_text(encoding="utf-8"))
    folder = _package(tmp_path, ("_internal/libz.so.1", "README.txt"), qt_version=data["qt_version_of_third_party_text"])
    script = folder / "install-menu-entry.sh"
    script.write_bytes(b"#!/bin/sh\n")
    os.chmod(script, 0o755)
    result = inventory.check_folder(folder, inventory.load(PROJECT_DIR / inventory.INVENTORY), "linux")
    assert result.uncovered == [] and result.ok


def test_run_check_annotates_on_github(tmp_path, capsys, monkeypatch) -> None:
    data = json.loads((PROJECT_DIR / inventory.INVENTORY).read_text(encoding="utf-8"))
    folder = _package(tmp_path, ("_internal/libunknown.so.1",), qt_version=data["qt_version_of_third_party_text"])
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    assert inventory.run_check(folder, PROJECT_DIR, sys.stdout, sys.stderr, "linux") == 1
    out = capsys.readouterr().out
    assert "::error title=Bestandsliste::ohne Eintrag: _internal/libunknown.so.1" in out
    monkeypatch.delenv("GITHUB_ACTIONS")
    assert inventory.run_check(folder, PROJECT_DIR, sys.stdout, sys.stderr, "linux") == 1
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


def test_software_built_into_python_has_a_notice_on_every_system() -> None:
    loaded = inventory.load(PROJECT_DIR / inventory.INVENTORY)
    text = (PROJECT_DIR / "packaging" / "licenses" / "python-incorporated.txt").read_text(encoding="utf-8")
    assert "Stefan Krah" in text and "mimalloc" in text and "HACL* Contributors" in text
    for system in inventory.SYSTEMS:
        assert "python-incorporated.txt" in [entry.text_file for entry in loaded.for_system(system).entries]


def test_missing_qt_module_is_refused(tmp_path) -> None:
    """The package ships plugins of qtimageformats; its notices were once forgotten (Spec 040 T023)."""
    with pytest.raises(ReleaseError, match="qtimageformats, qtwayland"):
        qt_notices.write_notices(_qt_sources(tmp_path), tmp_path, sys.stdout)
    text = (PROJECT_DIR / qt_notices.OUTPUT).read_text(encoding="utf-8")
    assert "== TIFF Software Distribution (libtiff)" in text and "== WebP (libwebp)" in text


def test_sources_of_different_versions_are_refused(tmp_path) -> None:
    sources = _qt_sources(tmp_path)
    (sources / "qtsvg-everywhere-src-6.12.1").rename(sources / "qtsvg-everywhere-src-6.12.2")
    with pytest.raises(ReleaseError, match="verschiedene Versionen"):
        qt_notices.source_modules(sources)
