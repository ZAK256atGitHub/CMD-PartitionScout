"""Which libraries stay in the package (Spec 040 T013; research R5)."""

from __future__ import annotations

import struct
import sys
import types
from pathlib import Path

import pytest

from tools.release import pe, windows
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
