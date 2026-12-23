"""Pictures of the application: ``python -m tools.release bildschirmfotos`` (Spec 042, research R10).

Opens the main window with images of test_data/real/ and saves what the widgets draw.
There is no Mac for a test by hand, so the release workflow makes these pictures on
GitHub's Macs. They are artifacts of the run, never part of a release.
"""

from __future__ import annotations

import lzma
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, TextIO

from tools.release.cli import ReleaseError

if TYPE_CHECKING:
    from PySide6.QtWidgets import QWidget

    from cmd_partitionscout.main_window import MainWindow

IMAGES = Path("test_data") / "real"
CHUNK = 1 << 20

PARTITIONS = "partitions"
DEV_BLOCK = "dev_block"
ANALYSIS = "analysis"
ABOUT = "about"
LICENSES = "licenses"


@dataclass(frozen=True)
class Screenshot:
    """One picture (Spec 042 data-model.md Screenshot)."""

    name: str
    image: str = ""         # scenario of test_data/real/, empty for no open file
    view: str = PARTITIONS
    dark: bool = False
    without: str = ""       # ending of a LUN file that is left out


SCREENSHOTS: tuple[Screenshot, ...] = (
    Screenshot("01-ohne-datei"),
    Screenshot("02-alle-typen-hell", "alle_typen"),
    Screenshot("03-alle-typen-dunkel", "alle_typen", dark=True),
    Screenshot("04-geloeschte-partitionen", "geloescht"),
    Screenshot("05-viele-luns", "viele_luns"),
    Screenshot("06-grosses-abbild", "gross"),
    Screenshot("07-fehlendes-laufwerk", "luns_grenze", without=".s10"),
    Screenshot("08-devblock", "viele_luns", DEV_BLOCK),
    Screenshot("09-analyse-hell", "alle_typen", ANALYSIS),
    Screenshot("10-analyse-dunkel", "alle_typen", ANALYSIS, dark=True),
    Screenshot("11-ueber", view=ABOUT),
    Screenshot("12-ueber-lizenzen", view=LICENSES),
    Screenshot("13-analyse-hinweise", "luns_grenze", ANALYSIS, without=".s10"),
)


def unpack(shot: Screenshot, images: Path, folder: Path) -> Path:
    """The files of the scenario in ``folder``; returns the DHD file."""
    for packed in sorted(images.glob(f"{shot.image}.*.xz")):
        target = folder / packed.name.removesuffix(".xz")
        if shot.without and target.suffix == shot.without:
            continue
        with lzma.open(packed) as reader, target.open("wb") as writer:
            size = 0
            while data := reader.read(CHUNK):
                # Mostly zeros: leave holes instead of writing up to 256 MiB.
                if data.strip(b"\0"):
                    writer.seek(size)
                    writer.write(data)
                size += len(data)
            writer.truncate(size)
    dhd = folder / f"{shot.image}.dhd"
    if not dhd.is_file():
        raise ReleaseError(f"Testabbild fehlt: {images / shot.image}.dhd.xz")
    return dhd


def _open(window: MainWindow, dhd: Path) -> None:
    from cmd_partitionscout.file_lock import LockResult

    result = window.project_file_manager.open(str(dhd))
    if result != LockResult.SUCCESS:
        raise ReleaseError(f"{dhd.name} lässt sich nicht öffnen: {result.value}")
    window.setWindowTitle(f"{window.APPLICATION_TITLE} - {dhd.name}")
    window._show_disk_set(dhd)


def _widget(shot: Screenshot, window: MainWindow) -> QWidget:
    """The window to take the picture of, with the wanted tab in front."""
    from cmd_partitionscout.about_dialog import AboutDialog

    if shot.view in (ABOUT, LICENSES):
        dialog = AboutDialog(window)
        dialog.tabs.setCurrentIndex(1 if shot.view == LICENSES else 0)
        dialog.show()
        return dialog
    window.top_tabs.setCurrentWidget({PARTITIONS: window.partition_table_view, DEV_BLOCK: window.dev_block_view,
                                      ANALYSIS: window.analysis_log_view}[shot.view])
    return window


def _set_colours(dark: bool) -> bool:
    """Choose the colour scheme; False if the platform plugin (``offscreen``) cannot switch it."""
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QApplication

    wanted = Qt.ColorScheme.Dark if dark else Qt.ColorScheme.Light
    QApplication.styleHints().setColorScheme(wanted)
    QApplication.processEvents()
    return QApplication.styleHints().colorScheme() == wanted


def _scroll_to_first_hint(window: MainWindow) -> None:
    """Show the icons of hints as well; a log without hints stays at its top."""
    from PySide6.QtWidgets import QAbstractItemView

    from cmd_partitionscout.analysis_log import HINT, SEVERITY_TEXTS

    tree = window.analysis_log_view.tree
    for index in range(tree.topLevelItemCount()):
        item = tree.topLevelItem(index)
        if item is not None and item.text(1) == SEVERITY_TEXTS[HINT]:
            tree.scrollToItem(item, QAbstractItemView.ScrollHint.PositionAtTop)
            return


def take(shot: Screenshot, images: Path, target: Path) -> Path:
    """Make one picture; needs a running QApplication."""
    from PySide6.QtWidgets import QApplication

    from cmd_partitionscout.main_window import MainWindow

    if not _set_colours(shot.dark) and shot.dark and QApplication.platformName() != "offscreen":
        raise ReleaseError(f"{shot.name}: Das dunkle Farbschema lässt sich nicht einschalten.")
    window = MainWindow()
    with tempfile.TemporaryDirectory() as folder:
        try:
            window.show()
            if shot.image:
                _open(window, unpack(shot, images, Path(folder)))
            widget = _widget(shot, window)
            if shot.view == ANALYSIS:
                _scroll_to_first_hint(window)
            for _ in range(5):      # layout, colours and scroll bars settle over several rounds
                QApplication.processEvents()
            path = target / f"{shot.name}.png"
            if not widget.grab().save(str(path)):
                raise ReleaseError(f"Bild nicht geschrieben: {path}")
        finally:
            window.close()          # releases the lock before the folder is deleted
    return path


def take_all(project: Path, target: Path, out: TextIO) -> list[Path]:
    """``bildschirmfotos``: every picture of SCREENSHOTS as a PNG file in ``target``."""
    from PySide6.QtWidgets import QApplication

    from cmd_partitionscout.app_icon import configure_application

    app = QApplication.instance() or QApplication(sys.argv[:1])
    if isinstance(app, QApplication):
        configure_application(app)
    target.mkdir(parents=True, exist_ok=True)
    paths = []
    for shot in SCREENSHOTS:
        paths.append(take(shot, project / IMAGES, target))
        print(paths[-1].name, file=out, flush=True)
    if QApplication.platformName() == "offscreen":
        print("Hinweis: Ohne Bildschirm (offscreen) sind auch die dunklen Fotos hell.", file=out)
    return paths
