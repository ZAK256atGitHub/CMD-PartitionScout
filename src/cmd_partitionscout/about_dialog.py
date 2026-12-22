"""The "Über CMD PartitionScout" dialog (Spec 032, contracts/about-dialog.md).

Two tabs: "Über" with name, version, description, copyright and the
technical details for bug reports; "Lizenzen" with the license notices of
the shipped software. The dialog only shows information and changes
nothing in the main window.
"""

from __future__ import annotations

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QFont, QFontDatabase, QGuiApplication
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QPlainTextEdit,
    QPushButton,
    QSplitter,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from cmd_partitionscout import app_icon
from cmd_partitionscout.about_info import (
    APPLICATION_NAME,
    copy_text,
    detail_lines,
    license_notices,
    license_text,
    system_info,
)

DESCRIPTION = (
    "Zeigt, was in Abbildern einer CMD HD (DHD-Dateien) steckt: Konfigurationsblock, "
    "Partitionstabelle und Partitionen."
)
COPYRIGHT = "Copyright (c) 2026 ZAK256"
LICENSE_SENTENCE = (
    "Veröffentlicht unter der MIT-Lizenz. Lizenzen der mitgelieferten Software: Reiter „Lizenzen“."
)
START_SIZE = (760, 520)
ICON_SIZE = 64  # Spec 036: app icon left of the name


class AboutDialog(QDialog):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"Über {APPLICATION_NAME}")
        self.setModal(True)
        self.info = system_info()

        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_about_tab(), "Über")
        self.tabs.addTab(self._build_licenses_tab(), "Lizenzen")

        self.button_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        close = self.button_box.button(QDialogButtonBox.StandardButton.Close)
        if close is not None:
            close.setText("Schließen")
        self.button_box.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addWidget(self.tabs)
        layout.addWidget(self.button_box)
        self._apply_start_size()

    def _build_about_tab(self) -> QWidget:
        tab = QWidget()
        self.name_label = QLabel(APPLICATION_NAME)
        font = QFont(self.name_label.font())
        font.setPointSizeF(font.pointSizeF() * 1.6)
        font.setBold(True)
        self.name_label.setFont(font)
        self.icon_label = QLabel()
        icon = app_icon.app_icon()
        if icon.isNull():
            self.icon_label.hide()
        else:
            self.icon_label.setPixmap(icon.pixmap(QSize(ICON_SIZE, ICON_SIZE), self.devicePixelRatioF()))
        self.version_label = QLabel(f"Version {self.info.application_version}")
        self.description_label = QLabel(DESCRIPTION)
        self.description_label.setWordWrap(True)
        self.copyright_label = QLabel(COPYRIGHT)
        self.license_label = QLabel(LICENSE_SENTENCE)
        self.license_label.setWordWrap(True)
        self.system_label = QLabel("\n".join(detail_lines(self.info)))
        self.copy_button = QPushButton("Kopieren")
        self.copy_button.clicked.connect(self.copy_details)

        name_row = QHBoxLayout()
        name_row.addWidget(self.icon_label)
        name_row.addSpacing(12)
        name_row.addWidget(self.name_label)
        name_row.addStretch(1)

        copy_row = QHBoxLayout()
        copy_row.addWidget(self.copy_button)
        copy_row.addStretch(1)

        layout = QVBoxLayout(tab)
        layout.addLayout(name_row)
        for label in (self.version_label, self.description_label,
                      self.copyright_label, self.license_label):
            layout.addWidget(label)
        layout.addSpacing(12)
        layout.addWidget(self.system_label)
        layout.addLayout(copy_row)
        layout.addStretch(1)
        return tab

    def _build_licenses_tab(self) -> QWidget:
        self.notices = license_notices()
        self.license_list = QListWidget()
        self.license_list.addItems([f"{n.name} {n.version}" for n in self.notices])
        self.license_name_label = QLabel()
        self.source_label = QLabel()
        self.source_label.setTextFormat(Qt.TextFormat.RichText)
        self.source_label.setOpenExternalLinks(True)
        self.license_text = QPlainTextEdit()
        self.license_text.setReadOnly(True)
        self.license_text.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.license_text.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))

        details = QWidget()
        details_layout = QVBoxLayout(details)
        details_layout.setContentsMargins(0, 0, 0, 0)
        details_layout.addWidget(self.license_name_label)
        details_layout.addWidget(self.source_label)
        details_layout.addWidget(self.license_text, 1)

        # List above the text: the GNU texts are preformatted at about 77
        # columns and need the full width of the dialog (research R5).
        splitter = QSplitter(Qt.Orientation.Vertical)
        splitter.addWidget(self.license_list)
        splitter.addWidget(details)
        splitter.setStretchFactor(1, 1)
        rows = len(self.notices)
        splitter.setSizes([self.license_list.sizeHintForRow(0) * rows + 8, 300])

        self.license_list.currentRowChanged.connect(self._show_notice)
        self.license_list.setCurrentRow(0)

        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.addWidget(splitter)
        return tab

    def _show_notice(self, row: int) -> None:
        """Shows license name, source link and full text of the selected entry."""
        if not 0 <= row < len(self.notices):
            return
        notice = self.notices[row]
        self.license_name_label.setText(notice.license_name)
        self.source_label.setText(f'<a href="{notice.source_url}">{notice.source_url}</a>')
        self.license_text.setPlainText(license_text(notice))

    def copy_details(self) -> None:
        """Puts name, version and technical details on the clipboard (FR-003b)."""
        QGuiApplication.clipboard().setText(copy_text(self.info))

    def _apply_start_size(self) -> None:
        """Start size, at most as large as the available screen (research R5)."""
        width, height = START_SIZE
        screen = self.screen() or QGuiApplication.primaryScreen()
        if screen is not None:
            available = screen.availableGeometry()
            width = min(width, available.width())
            height = min(height, available.height())
        self.resize(width, height)
