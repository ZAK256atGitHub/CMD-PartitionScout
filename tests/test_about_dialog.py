"""The "Über" dialog (Spec 032, contracts/about-dialog.md)."""

import os
import time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialogButtonBox

from cmd_partitionscout.about_dialog import AboutDialog
from cmd_partitionscout.about_info import copy_text, license_notices, license_text, system_info

DESCRIPTION = (
    "Zeigt, was in Abbildern einer CMD HD (DHD-Dateien) steckt: Konfigurationsblock, "
    "Partitionstabelle und Partitionen."
)
LICENSE_SENTENCE = (
    "Veröffentlicht unter der MIT-Lizenz. Lizenzen der mitgelieferten Software: Reiter „Lizenzen“."
)


def _dialog() -> AboutDialog:
    QApplication.instance() or QApplication([])
    return AboutDialog()


# --- User Story 1: tab "Über" ------------------------------------------------


def test_dialog_has_title_two_tabs_and_starts_on_about() -> None:
    dialog = _dialog()
    assert dialog.windowTitle() == "Über CMD PartitionScout"
    assert dialog.isModal()
    assert [dialog.tabs.tabText(i) for i in range(dialog.tabs.count())] == ["Über", "Lizenzen"]
    assert dialog.tabs.currentIndex() == 0


def test_about_tab_shows_texts_from_the_contract() -> None:
    # Spec 032 FR-002, FR-003b, FR-009: visible texts equal the contract.
    dialog = _dialog()
    info = system_info()
    assert dialog.name_label.text() == "CMD PartitionScout"
    assert dialog.version_label.text() == f"Version {info.application_version}"
    assert dialog.description_label.text() == DESCRIPTION
    assert dialog.copyright_label.text() == "Copyright (c) 2026 ZAK256"
    assert dialog.license_label.text() == LICENSE_SENTENCE
    assert dialog.system_label.text().splitlines() == [
        f"Python: {info.python_version}",
        f"Qt: {info.qt_version}",
        f"PySide6: {info.pyside_version}",
        f"Betriebssystem: {info.operating_system}",
    ]
    assert dialog.copy_button.text() == "Kopieren"
    close = dialog.button_box.button(QDialogButtonBox.StandardButton.Close)
    assert close is not None and close.text() == "Schließen"


def test_version_shows_unknown_without_package_metadata(monkeypatch) -> None:
    from importlib import metadata

    from cmd_partitionscout import about_info

    def missing(name: str) -> str:
        raise metadata.PackageNotFoundError(name)

    monkeypatch.setattr(about_info.metadata, "version", missing)
    assert _dialog().version_label.text() == "Version unbekannt"


def test_copy_button_puts_the_details_on_the_clipboard() -> None:
    dialog = _dialog()
    clipboard = QGuiApplication.clipboard()
    clipboard.setText("vorher")
    dialog.copy_button.click()
    assert clipboard.text() == copy_text(system_info())


def test_close_button_and_escape_close_the_dialog() -> None:
    app = QApplication.instance() or QApplication([])
    dialog = _dialog()
    dialog.show()
    app.processEvents()
    close = dialog.button_box.button(QDialogButtonBox.StandardButton.Close)
    assert close is not None
    close.click()
    assert not dialog.isVisible()

    dialog = _dialog()
    dialog.show()
    app.processEvents()
    QTest.keyClick(dialog, Qt.Key.Key_Escape)
    assert not dialog.isVisible()


def test_dialog_opens_in_under_one_second() -> None:
    # Spec 032 SC-001: building and showing the dialog (without exec).
    app = QApplication.instance() or QApplication([])
    start = time.perf_counter()
    dialog = _dialog()
    dialog.show()
    app.processEvents()
    assert time.perf_counter() - start < 1.0
    dialog.close()


# --- Spec 032 US2: "Lizenzen" tab --------------------------------------------


def test_license_list_shows_one_row_per_notice() -> None:
    dialog = _dialog()
    notices = license_notices()
    assert dialog.license_list.count() == len(notices)
    for row, notice in enumerate(notices):
        assert dialog.license_list.item(row).text() == f"{notice.name} {notice.version}"
    assert dialog.license_list.currentRow() == 0
    assert dialog.license_text.isReadOnly()
    assert dialog.license_text.toPlainText() == license_text(notices[0])


def test_changing_the_selection_replaces_name_link_and_text() -> None:
    dialog = _dialog()
    notices = license_notices()
    assert dialog.source_label.openExternalLinks()
    for row in range(1, len(notices)):
        dialog.license_list.setCurrentRow(row)
        notice = notices[row]
        assert dialog.license_name_label.text() == notice.license_name
        assert notice.source_url in dialog.source_label.text()
        assert dialog.license_text.toPlainText() == license_text(notice)


def test_dialog_is_not_larger_than_the_screen() -> None:
    dialog = _dialog()
    available = dialog.screen().availableGeometry()
    assert dialog.width() <= available.width()
    assert dialog.height() <= available.height()


# --- Spec 036: app icon in the "Über" tab ----------------------------------


def test_about_tab_shows_the_app_icon_left_of_the_name() -> None:
    dialog = _dialog()
    dialog.show()
    QApplication.processEvents()
    pixmap = dialog.icon_label.pixmap()
    assert dialog.icon_label.isVisible()
    assert not pixmap.isNull()
    assert pixmap.deviceIndependentSize().toSize().width() == 64
    assert pixmap.deviceIndependentSize().toSize().height() == 64
    icon_box = dialog.icon_label.geometry()
    name_box = dialog.name_label.geometry()
    assert icon_box.right() < name_box.left()
    assert icon_box.top() < name_box.center().y() < icon_box.bottom()
    dialog.close()


def test_icon_is_hidden_without_icon_files(monkeypatch, tmp_path) -> None:
    from cmd_partitionscout import app_icon

    monkeypatch.setattr(app_icon, "icon_dir", lambda: tmp_path)
    dialog = _dialog()
    dialog.show()
    QApplication.processEvents()
    assert not dialog.icon_label.isVisible()
    dialog.close()


def test_copied_text_is_unchanged_by_the_icon() -> None:
    dialog = _dialog()
    dialog.copy_details()
    assert QGuiApplication.clipboard().text() == copy_text(dialog.info)
