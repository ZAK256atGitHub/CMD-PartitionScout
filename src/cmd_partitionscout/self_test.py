"""Self test of a packaged application (Spec 038, research R8).

With ``CMD_PS_SELBSTTEST=1`` the application builds its main window as usual,
runs the event loop once and quits. Before quitting it checks what a broken
package typically lacks: the version (package metadata), every license text,
the icon and, in the package, the Qt platform plugins for X11 and Wayland. The
release workflow starts the AppImage this way before it publishes anything.
"""

from __future__ import annotations

import os
import sys
from collections.abc import Mapping
from pathlib import Path
from typing import TextIO

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from cmd_partitionscout import about_info, app_icon

ENV_VARIABLE = "CMD_PS_SELBSTTEST"
# Qt platform plugins a Linux package must ship (spec edge case Wayland/X11).
PLATFORM_PLUGINS: dict[str, str] = {"xcb": "libqxcb.so", "wayland": "libqwayland*.so"}


def requested(environ: Mapping[str, str] = os.environ) -> bool:
    return environ.get(ENV_VARIABLE) == "1"


def is_frozen() -> bool:
    """True when running from a PyInstaller package."""
    return bool(getattr(sys, "frozen", False))


def qt_plugin_dir() -> Path:
    """Plugin folder of the Qt that PySide6 brings along."""
    import PySide6

    return Path(PySide6.__file__).resolve().parent / "Qt" / "plugins"


def missing_platform_plugins(plugin_dir: Path) -> list[str]:
    """Names of the platform plugins that are not in ``plugin_dir/platforms``."""
    platforms = plugin_dir / "platforms"
    return [name for name, pattern in PLATFORM_PLUGINS.items() if not any(platforms.glob(pattern))]


def problems(frozen: bool | None = None, plugin_dir: Path | None = None) -> list[str]:
    """Reasons why the self test fails; empty if everything is in place."""
    reasons = []
    if about_info.application_version() == about_info.UNKNOWN:
        reasons.append("Version der Anwendung ist unbekannt (Paket-Metadaten fehlen).")
    for notice in about_info.license_notices():
        try:
            if not about_info.license_text(notice).strip():
                reasons.append(f"Lizenztext ist leer: {notice.name}")
        except OSError:
            reasons.append(f"Lizenztext fehlt: {notice.name} ({notice.text_file})")
    if app_icon.app_icon().isNull():
        reasons.append("App-Symbol fehlt.")
    if is_frozen() if frozen is None else frozen:
        for name in missing_platform_plugins(plugin_dir or qt_plugin_dir()):
            reasons.append(f"Qt-Anbindung fehlt im Paket: {name} ({PLATFORM_PLUGINS[name]}).")
    return reasons


def run(app: QApplication, out: TextIO = sys.stdout) -> int:
    """Run the event loop once (the main window is shown), then check; exit code 0 or 1."""
    QTimer.singleShot(0, app.quit)
    app.exec()
    reasons = problems()
    if reasons:
        print("Selbsttest fehlgeschlagen:", file=out)
        for reason in reasons:
            print(f"  {reason}", file=out)
        return 1
    count = len(about_info.license_notices())
    print(f"Selbsttest bestanden: {about_info.APPLICATION_NAME} {about_info.application_version()}, "
          f"{count} Lizenzhinweise", file=out)
    return 0
