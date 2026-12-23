"""Self test of a packaged application (Spec 038, research R8).

With ``CMD_PS_SELBSTTEST=1`` the application builds its main window as usual,
runs the event loop once and quits. Before quitting it checks what a broken
package typically lacks: the version (package metadata), every license text,
the icon and, in the package, the Qt platform plugins of the system. The release
workflow starts the packages this way before it publishes anything. On Windows
the package has no console; ``CMD_PS_SELBSTTEST_BERICHT=<file>`` also writes the
messages to a file (Spec 040 data-model.md SelfTestReport).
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
REPORT_VARIABLE = "CMD_PS_SELBSTTEST_BERICHT"
# Qt platform plugins a package must ship, per system (Linux: Wayland and X11).
PLATFORM_PLUGINS: dict[str, dict[str, str]] = {
    "linux": {"xcb": "libqxcb.so", "wayland": "libqwayland*.so"},
    "windows": {"windows": "qwindows.dll"},
    "macos": {"cocoa": "libqcocoa.dylib"},
}


def requested(environ: Mapping[str, str] = os.environ) -> bool:
    return environ.get(ENV_VARIABLE) == "1"


def is_frozen() -> bool:
    """True when running from a PyInstaller package."""
    return bool(getattr(sys, "frozen", False))


def qt_plugin_dir(system: str | None = None) -> Path:
    """Plugin folder of the Qt that PySide6 brings along."""
    import PySide6

    folder = Path(PySide6.__file__).resolve().parent
    return folder / "plugins" if (system or about_info.package_system()) == "windows" else folder / "Qt" / "plugins"


def missing_platform_plugins(plugin_dir: Path, system: str | None = None) -> list[str]:
    """Names of the platform plugins that are not in ``plugin_dir/platforms``."""
    platforms = plugin_dir / "platforms"
    plugins = PLATFORM_PLUGINS[system or about_info.package_system()]
    return [name for name, pattern in plugins.items() if not any(platforms.glob(pattern))]


def problems(frozen: bool | None = None, plugin_dir: Path | None = None, system: str | None = None) -> list[str]:
    """Reasons why the self test fails; empty if everything is in place."""
    system = system or about_info.package_system()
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
        for name in missing_platform_plugins(plugin_dir or qt_plugin_dir(system), system):
            reasons.append(f"Qt-Anbindung fehlt im Paket: {name} ({PLATFORM_PLUGINS[system][name]}).")
    return reasons


def report(text: str, out: TextIO | None, environ: Mapping[str, str] = os.environ) -> bool:
    """Write the messages to ``out`` (None without a console) and to the report file, if one is asked for."""
    if out is not None:
        out.write(text)
    target = environ.get(REPORT_VARIABLE)
    if target:
        try:
            Path(target).write_text(text, encoding="utf-8")
        except OSError as error:
            if out is not None:
                out.write(f"Bericht nicht geschrieben: {error}\n")
            return False
    return True


def run(app: QApplication, out: TextIO | None = None) -> int:
    """Run the event loop once (the main window is shown), then check; exit code 0 or 1."""
    QTimer.singleShot(0, app.quit)
    app.exec()
    reasons = problems()
    if reasons:
        lines = ["Selbsttest fehlgeschlagen:", *(f"  {reason}" for reason in reasons)]
    else:
        lines = [f"Selbsttest bestanden: {about_info.APPLICATION_NAME} {about_info.application_version()}, "
                 f"{len(about_info.license_notices())} Lizenzhinweise"]
    written = report("\n".join(lines) + "\n", sys.stdout if out is None else out)
    return 0 if written and not reasons else 1
