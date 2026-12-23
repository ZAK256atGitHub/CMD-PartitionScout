"""The application icon (Spec 036, contracts/app-icon.md).

The icon is drawn once as icons/app-icon.svg; the PNG files next to it are
generated from it with ``python -m tools.app_icon``. At run time only the
PNG files are loaded, so no SVG image plugin is needed.
"""

from __future__ import annotations

import sys
from importlib import resources
from typing import TYPE_CHECKING

from PySide6.QtCore import QSize
from PySide6.QtGui import QGuiApplication, QIcon

if TYPE_CHECKING:
    if sys.version_info >= (3, 11):
        from importlib.resources.abc import Traversable
    else:
        from importlib.abc import Traversable

ICON_SIZES: tuple[int, ...] = (16, 22, 24, 32, 48, 64, 128, 256, 512)
# Same as the program name in pyproject.toml ([project.scripts]); desktops
# on Wayland find the icon of a window through it (research R4).
DESKTOP_FILE_NAME = "cmd-partitionscout"


def icon_dir() -> Traversable:
    """The folder with the icon files inside the installed package."""
    return resources.files("cmd_partitionscout") / "icons"


def png_name(size: int) -> str:
    return f"app-icon-{size}.png"


def app_icon() -> QIcon:
    """All available sizes of the icon; an empty icon if the files are missing."""
    icon = QIcon()
    folder = icon_dir()
    for size in ICON_SIZES:
        file = folder / png_name(size)
        if file.is_file():
            icon.addFile(str(file), QSize(size, size))
    return icon


def _has_own_dock_icon() -> bool:
    return sys.platform == "darwin" and bool(getattr(sys, "frozen", False))


def configure_application(app: QGuiApplication) -> None:
    """Set the icon of all windows and the desktop name (FR-004, FR-005).

    Not in the macOS package: there it would replace the icon of the app in the
    Dock, which has the shape macOS expects (Spec 042 R8).
    """
    icon = app_icon()
    if not icon.isNull() and not _has_own_dock_icon():
        app.setWindowIcon(icon)
    QGuiApplication.setDesktopFileName(DESKTOP_FILE_NAME)
