"""Tab "Analyse": the analysis log as an expandable tree (Spec 017,
contracts/analysis-log-view.md)."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QDateTime, QLocale, QPoint, QRect, QSize, Qt, Signal
from PySide6.QtGui import QBrush, QCursor, QFontMetrics, QGuiApplication, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFileDialog,
    QHeaderView,
    QHBoxLayout,
    QLabel,
    QMenu,
    QMessageBox,
    QPushButton,
    QStyle,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from cmd_partitionscout.analysis_log import (
    ERROR,
    HINT,
    INFO,
    SEVERITY_TEXTS,
    TARGET_DISK,
    TARGET_FIELD,
    TARGET_PARTITION,
    TARGET_SLOT,
    AnalysisLog,
    LogTarget,
    log_to_markdown,
    log_to_text,
)
from cmd_partitionscout.item_delegate import (
    ERROR_COLOR,
    HINT_COLOR,
    LINK_COLOR,
    ItemDelegate,
    extra_cell_width,
)
from cmd_partitionscout.macos_look import info_icon

EMPTY_MESSAGE = "Noch keine Datei geöffnet"
SHOW_TOOLTIP = "Doppelklick: anzeigen"
JUMP_HINT = (
    "Einträge mit „→“ in der Spalte „Anzeigen in“ lassen sich per Doppelklick, mit "
    "„Anzeigen“ oder über das Kontextmenü in der genannten Ansicht zeigen."
)
TARGET_LABELS = {
    TARGET_SLOT: "→ DevBlock",
    TARGET_FIELD: "→ DevBlock",
    TARGET_PARTITION: "→ Partitionen",
    TARGET_DISK: "→ Grafik",
}
TARGET_ROLE = Qt.ItemDataRole.UserRole


def _counts(hints: int, errors: int) -> str:
    parts = []
    if hints:
        parts.append(f"{hints} Hinweis" if hints == 1 else f"{hints} Hinweise")
    if errors:
        parts.append(f"{errors} Fehler")
    return ", ".join(parts)


class _WrappingDelegate(ItemDelegate):
    """Row height of the text column follows its width (word wrap)."""

    TEXT_COLUMN = 2

    def __init__(self, tree: QTreeWidget) -> None:
        super().__init__(tree)
        self._tree = tree

    def sizeHint(self, option, index) -> QSize:
        size = super().sizeHint(option, index)
        if index.column() != self.TEXT_COLUMN:
            return size
        width = self._tree.columnWidth(self.TEXT_COLUMN) - 8
        if index.parent().isValid():
            width -= self._tree.indentation()
        font = index.data(Qt.ItemDataRole.FontRole) or option.font
        rect = QFontMetrics(font).boundingRect(
            QRect(0, 0, max(50, width), 100000),
            int(Qt.TextFlag.TextWordWrap),
            index.data(Qt.ItemDataRole.DisplayRole) or "",
        )
        return QSize(size.width(), max(size.height(), rect.height() + 6))


class AnalysisLogView(QWidget):
    """Log of the last opening attempt; display only.

    ``target_activated`` carries the ``LogTarget`` of an entry the user
    double-clicked or chose "Anzeigen" for.
    """

    target_activated = Signal(object)

    COLUMNS = ("Nr.", "Stufe", "Schritt", "Anzeigen in", "Werte")
    NUMBER_COLUMN_WIDTH = 70
    TEXT_COLUMN = 2
    TARGET_COLUMN = 3
    VALUES_COLUMN = 4

    def __init__(self) -> None:
        super().__init__()
        self._log: AnalysisLog | None = None

        self.header_label = QLabel(EMPTY_MESSAGE)
        self.header_label.setWordWrap(True)
        self.header_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)

        self.expand_button = QPushButton("Alle aufklappen")
        self.collapse_button = QPushButton("Alle zuklappen")
        self.copy_button = QPushButton("Kopieren")
        self.save_button = QPushButton("Speichern …")
        self.show_button = QPushButton("Anzeigen")
        self.show_button.setToolTip("Zeigt den gewählten Eintrag in der Ansicht aus „Anzeigen in“.")
        self.jump_hint = QLabel(JUMP_HINT)
        self.jump_hint.setWordWrap(True)

        self.tree = QTreeWidget()
        self.tree.setColumnCount(len(self.COLUMNS))
        self.tree.setHeaderLabels(self.COLUMNS)
        self.tree.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.tree.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tree.setUniformRowHeights(False)
        self.tree.setWordWrap(True)
        self.tree.setAlternatingRowColors(True)
        self.tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tree.setTextElideMode(Qt.TextElideMode.ElideNone)
        self.tree.setItemDelegate(_WrappingDelegate(self.tree))
        header = self.tree.header()
        header.setStretchLastSection(False)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.tree.setColumnWidth(0, self.NUMBER_COLUMN_WIDTH)
        self.tree.setColumnWidth(1, 90)
        self.tree.setColumnWidth(self.TARGET_COLUMN, 110)
        self.tree.setColumnWidth(self.VALUES_COLUMN, 260)
        # Pointing hand over entries that can be shown elsewhere.
        self.tree.setMouseTracking(True)
        # Row heights depend on the width of the text column (word wrap).
        header.sectionResized.connect(lambda *_: self.tree.doItemsLayout())

        buttons = QHBoxLayout()
        for button in (self.expand_button, self.collapse_button, self.copy_button, self.save_button):
            buttons.addWidget(button)
        buttons.addSpacing(16)
        buttons.addWidget(self.show_button)
        buttons.addStretch(1)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.addWidget(self.header_label)
        layout.addLayout(buttons)
        layout.addWidget(self.jump_hint)
        layout.addWidget(self.tree)

        self.expand_button.clicked.connect(self.tree.expandAll)
        self.collapse_button.clicked.connect(self.tree.collapseAll)
        self.copy_button.clicked.connect(self.copy_to_clipboard)
        self.save_button.clicked.connect(lambda: self.save_to_file())
        self.show_button.clicked.connect(self.show_selected)
        self.tree.itemDoubleClicked.connect(self._on_item_double_clicked)
        self.tree.itemSelectionChanged.connect(self._update_show_button)
        self.tree.itemEntered.connect(self._on_item_entered)
        self.tree.viewportEntered.connect(self._on_viewport_entered)
        self.tree.customContextMenuRequested.connect(self._on_context_menu)
        self.copy_shortcut = QShortcut(QKeySequence(QKeySequence.StandardKey.Copy), self.tree)
        self.copy_shortcut.setContext(Qt.ShortcutContext.WidgetShortcut)
        self.copy_shortcut.activated.connect(self.copy_to_clipboard)

        self.clear()

    # --- content -------------------------------------------------------------

    def log(self) -> AnalysisLog | None:
        return self._log

    def clear(self) -> None:
        self._log = None
        self.tree.clear()
        self.header_label.setText(EMPTY_MESSAGE)
        self._set_buttons_enabled(False)
        self._update_show_button()

    def set_log(self, log: AnalysisLog) -> None:
        self._log = log
        self.tree.clear()
        opened = QLocale().toString(QDateTime(log.opened_at), QLocale.FormatType.ShortFormat)
        outcome = "erfolgreich geöffnet" if log.success else "Öffnen fehlgeschlagen"
        summary = _counts(log.hint_count, log.error_count) or "keine Hinweise"
        self.header_label.setText(
            f"<b>Analyse: {log.file_name}</b> – {outcome} am {opened} – {summary}"
            f"<br>{log.file_path}"
        )
        for step in log.steps:
            counts = _counts(step.hint_count, step.error_count)
            title = f"{step.title} ({counts})" if counts else step.title
            item = self._item(str(step.number), step.severity, f"{title}: {step.result}",
                              step.values, None, step.explanations)
            font = item.font(2)
            font.setBold(True)
            item.setFont(2, font)
            self.tree.addTopLevelItem(item)
            for entry in step.entries:
                item.addChild(self._item(entry.number, entry.severity, entry.text, entry.values,
                                         entry.target, entry.explanations))
            item.setExpanded(step.expanded_initially)
        self._fit_number_column(log)
        self._set_buttons_enabled(True)
        self._update_show_button()

    def _fit_number_column(self, log: AnalysisLog) -> None:
        """Room for the longest entry number, also of collapsed steps; the
        indentation depends on the style (Windows 11: 30 pixels)."""
        metrics = QFontMetrics(self.tree.font())
        widest = max(
            (metrics.horizontalAdvance(entry.number) for step in log.steps for entry in step.entries),
            default=0,
        )
        width = 2 * self.tree.indentation() + widest + 10 + extra_cell_width()
        self.tree.setColumnWidth(0, max(self.NUMBER_COLUMN_WIDTH, width))

    def _item(self, number: str, severity: str, text: str, values: str,
              target: LogTarget | None, explanations: tuple[str, ...]) -> QTreeWidgetItem:
        jump = TARGET_LABELS.get(target.kind, "→") if target is not None else ""
        item = QTreeWidgetItem([number, SEVERITY_TEXTS[severity], text, jump, values])
        icon = {
            INFO: QStyle.StandardPixmap.SP_MessageBoxInformation,
            HINT: QStyle.StandardPixmap.SP_MessageBoxWarning,
            ERROR: QStyle.StandardPixmap.SP_MessageBoxCritical,
        }[severity]
        own_icon = info_icon() if severity == INFO else None
        item.setIcon(1, own_icon or self.style().standardIcon(icon))
        color = {ERROR: ERROR_COLOR, HINT: HINT_COLOR}.get(severity)
        tooltip = "\n".join([text, *explanations, *([SHOW_TOOLTIP] if target is not None else [])])
        for column in range(len(self.COLUMNS)):
            if color is not None:
                item.setForeground(column, QBrush(color))
            item.setToolTip(column, tooltip)
        if target is not None:
            item.setForeground(self.TARGET_COLUMN, QBrush(LINK_COLOR))
            font = item.font(self.TARGET_COLUMN)
            font.setUnderline(True)
            item.setFont(self.TARGET_COLUMN, font)
        item.setData(0, TARGET_ROLE, target)
        return item

    def _update_show_button(self) -> None:
        items = self.tree.selectedItems()
        self.show_button.setEnabled(bool(items) and self.target_of(items[0]) is not None)

    def show_selected(self) -> None:
        items = self.tree.selectedItems()
        target = self.target_of(items[0]) if items else None
        if target is not None:
            self.target_activated.emit(target)

    def _on_item_entered(self, item: QTreeWidgetItem, _column: int = 0) -> None:
        viewport = self.tree.viewport()
        if self.target_of(item) is not None:
            viewport.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        else:
            viewport.unsetCursor()

    def _on_viewport_entered(self) -> None:
        # A Python slot: connecting the signal straight to the viewport's
        # unsetCursor makes PySide warn "Cannot add dynamic method", because
        # the viewport is a plain QWidget without a Python wrapper.
        self.tree.viewport().unsetCursor()

    def _set_buttons_enabled(self, enabled: bool) -> None:
        for button in (self.expand_button, self.collapse_button, self.copy_button, self.save_button):
            button.setEnabled(enabled)

    # --- targets -------------------------------------------------------------

    @staticmethod
    def target_of(item: QTreeWidgetItem | None) -> LogTarget | None:
        return None if item is None else item.data(0, TARGET_ROLE)

    def _on_item_double_clicked(self, item: QTreeWidgetItem, _column: int = 0) -> None:
        target = self.target_of(item)
        if target is not None:
            self.target_activated.emit(target)

    def context_menu_for(self, item: QTreeWidgetItem | None) -> QMenu:
        menu = QMenu(self)
        action = menu.addAction("Anzeigen")
        target = self.target_of(item)
        action.setEnabled(target is not None)
        if target is not None:
            action.triggered.connect(lambda: self.target_activated.emit(target))
        return menu

    def _on_context_menu(self, position: QPoint) -> None:
        item = self.tree.itemAt(position)
        if item is None:
            return
        self.context_menu_for(item).exec(self.tree.viewport().mapToGlobal(position))

    # --- copy and save -------------------------------------------------------

    def copy_to_clipboard(self) -> None:
        if self._log is not None:
            QGuiApplication.clipboard().setText(log_to_text(self._log))

    def suggested_path(self) -> Path | None:
        if self._log is None:
            return None
        path = self._log.file_path
        return path.with_name(f"{path.stem}_analyse.md")

    def save_to_file(self, path: str | Path | None = None) -> bool:
        if self._log is None:
            return False
        if path is None:
            selected, _ = QFileDialog.getSaveFileName(
                self, "Analyse speichern", str(self.suggested_path()), "Markdown-Dateien (*.md)"
            )
            if not selected:
                return False
            path = selected
        target = Path(path)
        if not target.suffix:
            target = target.with_suffix(".md")
        try:
            target.write_text(log_to_markdown(self._log), encoding="utf-8")
        except OSError as error:
            QMessageBox.warning(
                self,
                "Analyse speichern",
                f"Die Datei {target.name} konnte nicht gespeichert werden: {error.strerror or error}",
            )
            return False
        return True
