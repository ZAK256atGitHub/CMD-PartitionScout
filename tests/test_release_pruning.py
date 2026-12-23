"""Which libraries stay in the package (Spec 040 T013; research R5)."""

from __future__ import annotations

import struct
import sys
import types
from pathlib import Path

import pytest

from tools.release import macho, macos, pe, windows
from tools.release.cli import ReleaseError
from tools.release.pruning import prune, windows_name

LINUX = [
    ("PySide6/QtCore.abi3.so", "/s/QtCore.abi3.so", "EXTENSION"),
    ("PySide6/Qt/lib/libQt6Core.so.6", "/s/libQt6Core.so.6", "BINARY"),
    ("libz.so.1", "/s/libz.so.1", "BINARY"),
    ("libdbus-1.so.3", "/s/libdbus-1.so.3", "BINARY"),
    ("libgtk-3.so.0", "/s/libgtk-3.so.0", "BINARY"),
    ("libQt6Core.so.6", "/s/libQt6Core.so.6", "SYMLINK"),
]
LINUX_NEEDED = {
    "QtCore.abi3.so": ["libQt6Core.so.6"],
    "libQt6Core.so.6": ["libz.so.1", "libdbus-1.so.3", "libc.so.6"],
    "libgtk-3.so.0": ["libz.so.1"],
}


def test_linux_result_as_before() -> None:
    """Only the last entry of a name counts, order kept, never-shipped names left out."""
    kept = prune(LINUX, lambda dest: dest.endswith(".abi3.so"), {"libdbus-1.so.3"},
                 lambda path: LINUX_NEEDED.get(path.name, []))
    assert [entry[0] for entry in kept] == ["PySide6/QtCore.abi3.so", "libz.so.1", "libQt6Core.so.6"]


# --- Windows -------------------------------------------------------------------

WINDOWS = [
    ("PySide6\\QtCore.pyd", "C:\\s\\QtCore.pyd", "EXTENSION"),
    ("PySide6\\Qt6Core.dll", "C:\\s\\Qt6Core.dll", "BINARY"),
    ("PySide6\\MSVCP140.dll", "C:\\p\\msvcp140.dll", "BINARY"),
    ("shiboken6\\MSVCP140.dll", "C:\\b\\msvcp140.dll", "BINARY"),
    ("PySide6\\opengl32sw.dll", "C:\\s\\opengl32sw.dll", "BINARY"),
    ("PySide6\\plugins\\platforms\\qwindows.dll", "C:\\s\\qwindows.dll", "BINARY"),
    ("PySide6\\plugins\\platforms\\qminimal.dll", "C:\\s\\qminimal.dll", "BINARY"),
    ("PySide6\\plugins\\imageformats\\qpdf.dll", "C:\\s\\qpdf.dll", "BINARY"),
    ("PySide6\\Qt6Pdf.dll", "C:\\s\\Qt6Pdf.dll", "BINARY"),
    ("python3.dll", "C:\\s\\python3.dll", "BINARY"),
    ("python314.dll", "C:\\s\\python314.dll", "BINARY"),
    ("ucrtbase.dll", "C:\\s\\ucrtbase.dll", "BINARY"),
    ("api-ms-win-crt-heap-l1-1-0.dll", "C:\\s\\api.dll", "BINARY"),
]
WINDOWS_NEEDED = {
    "qtcore.pyd": ["Qt6Core.dll", "KERNEL32.dll"],
    "qt6core.dll": ["msvcp140.dll", "ucrtbase.dll", "api-ms-win-crt-heap-l1-1-0.dll"],
    "qpdf.dll": ["Qt6Pdf.dll"],
}


def test_windows_names_ignore_case_and_keep_every_copy() -> None:
    kept = [entry[0] for entry in windows.prune_binaries(
        WINDOWS, lambda path: WINDOWS_NEEDED.get(windows_name(str(path)), []))]
    assert kept == ["PySide6\\QtCore.pyd", "PySide6\\Qt6Core.dll", "PySide6\\MSVCP140.dll",
                    "shiboken6\\MSVCP140.dll", "PySide6\\plugins\\platforms\\qwindows.dll",
                    "python3.dll", "python314.dll"]


def test_windows_name() -> None:
    assert windows_name("PySide6\\Qt6Core.DLL") == windows_name("PySide6/qt6core.dll") == "qt6core.dll"


@pytest.mark.parametrize(("dest", "root"), [
    ("_ssl.pyd", True), ("shiboken6\\Shiboken.pyd", True), ("python314.dll", True), ("python3.dll", True),
    ("PySide6\\plugins\\platforms\\qoffscreen.dll", True), ("PySide6\\plugins\\styles\\qmodernwindowsstyle.dll", True),
    ("PySide6\\plugins\\iconengines\\qsvgicon.dll", True), ("PySide6\\plugins\\imageformats\\qico.dll", True),
    ("PySide6\\plugins\\platforms\\qdirect2d.dll", False), ("PySide6\\plugins\\tls\\qschannelbackend.dll", False),
    ("PySide6\\Qt6Core.dll", False), ("libcrypto-3.dll", False),
])
def test_windows_roots(dest, root) -> None:
    assert windows.is_root(dest) is root


# --- reading PE files ------------------------------------------------------------

def _exe(path: Path, machine: int) -> Path:
    """The first bytes of a PE file: DOS header, PE signature and machine type."""
    data = bytearray(0x90)
    data[:2] = b"MZ"
    struct.pack_into("<I", data, 0x3C, 0x80)
    data[0x80:0x84] = b"PE\0\0"
    struct.pack_into("<H", data, 0x84, machine)
    path.write_bytes(data)
    return path


@pytest.mark.parametrize(("machine", "expected"), [(0x8664, "x64"), (0xAA64, "arm64"), (0x014C, "0x14c")])
def test_architecture_of_an_exe(tmp_path, machine, expected) -> None:
    assert pe.architecture(_exe(tmp_path / "a.exe", machine)) == expected


@pytest.mark.parametrize("content", [b"", b"\x7fELF" + bytes(200), b"MZ" + bytes(200)])
def test_other_files_have_no_architecture(tmp_path, content) -> None:
    (tmp_path / "a.exe").write_bytes(content)
    with pytest.raises(ValueError, match=r"a\.exe"):
        pe.architecture(tmp_path / "a.exe")


def test_imports_include_delayed_ones(tmp_path, monkeypatch) -> None:
    parsed = []

    class FakePE:
        def __init__(self, name: str, fast_load: bool) -> None:
            assert fast_load
            self.DIRECTORY_ENTRY_IMPORT = [types.SimpleNamespace(dll=b"Qt6Core.dll")]
            self.DIRECTORY_ENTRY_DELAY_IMPORT = [types.SimpleNamespace(dll=b"dwmapi.dll")]

        def __enter__(self):
            return self

        def __exit__(self, *exc: object) -> None:
            parsed.append("closed")

        def parse_data_directories(self, directories: list[int]) -> None:
            parsed.append(directories)

    fake = types.SimpleNamespace(PE=FakePE, DIRECTORY_ENTRY={
        "IMAGE_DIRECTORY_ENTRY_IMPORT": 1, "IMAGE_DIRECTORY_ENTRY_DELAY_IMPORT": 13})
    monkeypatch.setitem(sys.modules, "pefile", fake)
    assert pe.needed(tmp_path / "x.dll") == ["Qt6Core.dll", "dwmapi.dll"]
    assert parsed == [[1, 13], "closed"]


# --- macOS (Spec 042 T004, T005; research R4, R5) ----------------------------------

QT = "PySide6/Qt/lib"
MACOS_BINARIES = [
    ("PySide6/QtCore.abi3.so", "/s/QtCore.abi3.so", "EXTENSION"),
    (f"{QT}/QtCore.framework/Versions/A/QtCore", "/s/QtCore", "BINARY"),
    (f"{QT}/QtPdf.framework/Versions/A/QtPdf", "/s/QtPdf", "BINARY"),
    ("PySide6/Qt/plugins/platforms/libqcocoa.dylib", "/s/libqcocoa.dylib", "BINARY"),
    ("PySide6/Qt/plugins/platforms/libqminimal.dylib", "/s/libqminimal.dylib", "BINARY"),
    ("PySide6/Qt/plugins/imageformats/libqpdf.dylib", "/s/libqpdf.dylib", "BINARY"),
    ("Python.framework/Versions/3.14/Python", "/s/Python", "BINARY"),
    ("python3.14/lib-dynload/_ssl.so", "/s/_ssl.so", "EXTENSION"),
    ("libssl.3.dylib", "/s/libssl.3.dylib", "BINARY"),
    ("libncurses.6.dylib", "/s/libncurses.6.dylib", "BINARY"),
]
MACOS_DATAS = [
    ("cmd_partitionscout/licenses/MIT.txt", "/s/MIT.txt", "DATA"),
    *((f"{QT}/{name}.framework/{link}", target, kind) for name in ("QtCore", "QtPdf") for link, target, kind in (
        ("Versions/A/Resources/Info.plist", "/s/Info.plist", "DATA"), ("Versions/Current", "A", "SYMLINK"),
        (name, f"Versions/Current/{name}", "SYMLINK"))),
    ("QtCore", f"{QT}/QtCore.framework/Versions/A/QtCore", "SYMLINK"),
    ("QtPdf", f"{QT}/QtPdf.framework/Versions/A/QtPdf", "SYMLINK"),
    ("Python", "Python.framework/Versions/3.14/Python", "SYMLINK"),
    ("lib/libncurses.6.dylib", "../libncurses.6.dylib", "SYMLINK"),
]
MACOS_NEEDED = {
    "QtCore.abi3.so": ["@rpath/QtCore.framework/Versions/A/QtCore", "/usr/lib/libc++.1.dylib"],
    "libqpdf.dylib": ["@rpath/QtPdf.framework/Versions/A/QtPdf"],
    "_ssl.so": ["/Library/Frameworks/Python.framework/Versions/3.14/lib/libssl.3.dylib"],
}


def test_macos_frameworks_go_with_their_links_and_info_files() -> None:
    binaries, datas = macos.prune_toc(MACOS_BINARIES, MACOS_DATAS, lambda path: MACOS_NEEDED.get(path.name, []))
    assert [entry[0] for entry in binaries] == [
        "PySide6/QtCore.abi3.so", f"{QT}/QtCore.framework/Versions/A/QtCore",
        "PySide6/Qt/plugins/platforms/libqcocoa.dylib", "Python.framework/Versions/3.14/Python",
        "python3.14/lib-dynload/_ssl.so", "libssl.3.dylib"]
    assert [entry[0] for entry in datas] == [
        "cmd_partitionscout/licenses/MIT.txt", f"{QT}/QtCore.framework/Versions/A/Resources/Info.plist",
        f"{QT}/QtCore.framework/Versions/Current", f"{QT}/QtCore.framework/QtCore", "QtCore", "Python"]


def _thin(cpu: int, *libraries: str) -> bytes:
    """A 64-bit Mach-O header with one load command per library and one unrelated command."""
    commands = [struct.pack("<2I", 0x1B, 24) + bytes(16)]       # LC_UUID
    for index, name in enumerate(libraries):
        text = name.encode() + b"\0"
        text += bytes(-len(text) % 8)
        command = 0x80000018 if index % 2 else 0x0C             # weak and normal
        commands.append(struct.pack("<6I", command, 24 + len(text), 24, 0, 0, 0) + text)
    body = b"".join(commands)
    return struct.pack("<8I", 0xFEEDFACF, cpu, 0, 6, len(commands), len(body), 0, 0) + body


def _universal(*slices: bytes) -> bytes:
    start = 8 + 20 * len(slices)
    header, body = struct.pack(">2I", 0xCAFEBABE, len(slices)), b""
    for data in slices:
        header += struct.pack(">5I", struct.unpack_from("<I", data, 4)[0], 0, start + len(body), len(data), 0)
        body += data
    return header + body


INTEL, ARM = 0x01000007, 0x0100000C


def test_architectures_and_libraries_of_mach_o_files(tmp_path) -> None:
    thin, universal = tmp_path / "thin", tmp_path / "universal"
    thin.write_bytes(_thin(ARM, "@rpath/A", "/usr/lib/B.dylib"))
    universal.write_bytes(_universal(_thin(INTEL, "@rpath/A"), _thin(ARM, "@rpath/A", "@rpath/C")))
    assert macho.is_macho(thin) and macho.is_macho(universal)
    assert macho.architectures(thin) == ["arm64"]
    assert macho.needed(thin) == ["@rpath/A", "/usr/lib/B.dylib"]
    assert macho.architectures(universal) == ["x64", "arm64"]
    assert macho.needed(universal) == ["@rpath/A", "@rpath/C"]


@pytest.mark.parametrize("content", [b"", b"\x7fELF" + bytes(100), b"\xca\xfe\xba\xbe\0\0\0\x41" + bytes(100)])
def test_files_that_are_not_mach_o(tmp_path, content) -> None:
    path = tmp_path / "x"       # the last one is the start of a Java class file
    path.write_bytes(content)
    assert not macho.is_macho(path) and macho.needed(path) == []
    with pytest.raises(ValueError, match="keine Mach-O-Datei"):
        macho.architectures(path)


def test_app_must_be_built_for_its_architecture_only(tmp_path) -> None:
    app = tmp_path / macos.APP_FOLDER
    (app / "Contents" / "MacOS").mkdir(parents=True)
    with pytest.raises(ReleaseError, match="kein Programm"):
        macos.check_architecture(app, "arm64")
    (app / "Contents" / "MacOS" / "cmd-partitionscout").write_bytes(_thin(ARM))
    (app / "Contents" / "Info.plist").write_bytes(b"<plist/>")
    macos.check_architecture(app, "arm64")
    (app / "Contents" / "libx.dylib").write_bytes(_universal(_thin(INTEL), _thin(ARM)))
    with pytest.raises(ReleaseError, match=r"Contents/libx\.dylib \(x64, arm64\)"):
        macos.check_architecture(app, "arm64")
