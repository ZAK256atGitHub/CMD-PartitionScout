# PyInstaller spec of the release packages for Linux (Spec 038, research R1, R7, R9),
# Windows (Spec 040, research R5) and macOS (Spec 042, research R4, R5).
# Built by `python -m tools.release bauen`; a folder ("onedir") with the start
# program and the libraries as separate files, so the Qt libraries can be
# replaced (LGPL v3, FR-016). SPECPATH is the folder of this file.
from pathlib import Path

import re
import sys

from PyInstaller.utils.hooks import collect_data_files, copy_metadata

ROOT = Path(SPECPATH).parent
sys.path.insert(0, str(ROOT))
from tools.release import elf, inventory, macos, pruning, windows  # noqa: E402  (needs ROOT on the path)
from tools.release.cli import project_version  # noqa: E402
SYSTEM = inventory.current_system()
LICENSES = ROOT / "packaging" / "licenses"
BUNDLE_LICENSES = "cmd_partitionscout/bundle_licenses"

datas = collect_data_files("cmd_partitionscout")          # licenses/*.txt and icons/*
datas += copy_metadata("cmd-partitionscout")              # version in the "Über" dialog
datas += copy_metadata("PySide6_Essentials")              # Qt version for bestand_pruefen
# The inventory and the license texts of this system only.
texts = {entry.text_file for entry in inventory.load(LICENSES / "inventory.json").for_system(SYSTEM).entries}
datas += [(str(LICENSES / name), BUNDLE_LICENSES) for name in sorted(texts - {""} | {"inventory.json"})]

a = Analysis(
    [str(ROOT / "packaging" / "launcher.py")],
    datas=datas,
    # Not used by the application; QtWaylandClient, QtDBus and the platform
    # plugins (xcb, wayland, offscreen) must stay in the package.
    excludes=["tkinter", "unittest", "pydoc_data", "PySide6.QtNetwork", "PySide6.QtQml", "PySide6.QtQuick"],
    noarchive=False,
)
# --- keep only the Qt plugins the application needs (research R9) -------------
# Windows: tools/release/windows.py, macOS: tools/release/macos.py. The rest of this comment is about Linux.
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


if SYSTEM == "windows":
    a.binaries = windows.prune_binaries(a.binaries)
elif SYSTEM == "macos":
    a.binaries, a.datas = macos.prune_toc(a.binaries, a.datas)
else:
    a.binaries = pruning.prune(a.binaries, _is_root, NEVER_SHIPPED, elf.needed)

pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="cmd-partitionscout",
    strip=False,
    upx=False,
    console=False,      # Windows: no console window; the self test writes a report file
    # macOS: without target_arch the universal libraries are cut down to the running architecture.
    icon=str(ROOT / "packaging" / "windows" / "app-icon.ico") if SYSTEM == "windows" else None,
)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name="cmd-partitionscout")
if SYSTEM == "macos":
    # The app from the folder above, signed ad hoc by PyInstaller (contracts/macos-package.md).
    version = project_version(ROOT)
    app = BUNDLE(
        coll,
        name=macos.APP_FOLDER,
        icon=str(ROOT / "packaging" / "macos" / "app-icon.icns"),
        bundle_identifier=macos.BUNDLE_IDENTIFIER,
        version=version,
        info_plist={
            "CFBundleVersion": version,
            "CFBundleDevelopmentRegion": "de",
            "CFBundleLocalizations": ["de"],
            "LSMinimumSystemVersion": macos.MIN_MACOS,
            "NSHighResolutionCapable": True,
        },
    )
