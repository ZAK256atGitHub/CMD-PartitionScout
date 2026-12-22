# PyInstaller spec of the release package (Spec 038, research R1, R7, R9).
# Built by `python -m tools.release bauen`; a folder ("onedir") with the start
# program and the libraries as separate files, so the Qt libraries can be
# replaced (LGPL v3, FR-016). SPECPATH is the folder of this file.
from pathlib import Path

import re
import sys

from PyInstaller.utils.hooks import collect_data_files, copy_metadata

ROOT = Path(SPECPATH).parent
sys.path.insert(0, str(ROOT))
from tools.release import elf  # noqa: E402  (needs ROOT on the path)
LICENSES = ROOT / "packaging" / "licenses"
BUNDLE_LICENSES = "cmd_partitionscout/bundle_licenses"

datas = collect_data_files("cmd_partitionscout")          # licenses/*.txt and icons/*
datas += copy_metadata("cmd-partitionscout")              # version in the "Über" dialog
datas += copy_metadata("PySide6_Essentials")              # Qt version for bestand_pruefen
datas += [(str(path), BUNDLE_LICENSES) for path in sorted(LICENSES.glob("*")) if path.suffix in (".json", ".txt")]

a = Analysis(
    [str(ROOT / "packaging" / "launcher.py")],
    datas=datas,
    # Not used by the application; QtWaylandClient, QtDBus and the platform
    # plugins (xcb, wayland, offscreen) must stay in the package.
    excludes=["tkinter", "unittest", "pydoc_data", "PySide6.QtNetwork", "PySide6.QtQml", "PySide6.QtQuick"],
    noarchive=False,
)
# --- keep only the Qt plugins the application needs (research R9) -------------
# The PySide6 hooks collect every plugin; some of them pull in large stacks the
# application never uses (GTK 3 through the gtk3 platform theme, eglfs, vnc).
# Never shipped, taken from the user's system: the C++ runtime (the system's is
# newer; an older bundled one breaks graphics drivers that load it), D-Bus (on
# Ubuntu 22.04 it would pull in systemd, libgcrypt and more) and fontconfig with
# FreeType (a bundled one does not match the system's font configuration). All
# of them are on every Linux desktop.
KEPT_PLUGINS = re.compile(
    r"/Qt/plugins/(platforms/libq(xcb|wayland|offscreen)\.so|xcbglintegrations/|wayland-[a-z-]+/"
    r"|imageformats/|iconengines/|platforminputcontexts/|platformthemes/libqxdgdesktopportal\.so)"
)
NEVER_SHIPPED = {"libstdc++.so.6", "libgcc_s.so.1", "libdbus-1.so.3", "libfontconfig.so.1", "libfreetype.so.6"}


def _is_root(dest: str) -> bool:
    """Binaries loaded by Python or Qt themselves; everything else is kept only if a root needs it."""
    if "/Qt/plugins/" in dest:
        return KEPT_PLUGINS.search("/" + dest) is not None
    return dest.endswith(".abi3.so") or "lib-dynload/" in dest or Path(dest).name.startswith("libpython")


a.binaries = elf.prune(a.binaries, _is_root, NEVER_SHIPPED)

pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="cmd-partitionscout",
    strip=False,
    upx=False,
    console=False,
)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name="cmd-partitionscout")
