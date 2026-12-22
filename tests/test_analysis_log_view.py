"""Tab "Analyse" (Spec 017, contracts/analysis-log-view.md)."""

from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox

from cmd_partitionscout.analysis_log import (
    ERROR,
    HINT,
    INFO,
    AnalysisLog,
    LogEntry,
    LogStep,
    LogTarget,
    log_to_markdown,
    log_to_text,
)
from cmd_partitionscout.analysis_log_view import (
    EMPTY_MESSAGE,
    ERROR_COLOR,
    HINT_COLOR,
    JUMP_HINT,
    LINK_COLOR,
    SHOW_TOOLTIP,
    AnalysisLogView,
)

OPENED_AT = datetime(2026, 12, 12, 14, 3, 27)


def app() -> QApplication:
    return QApplication.instance() or QApplication([])


def sample_log(tmp_path: Path) -> AnalysisLog:
    ok = LogStep(1, "Datei prüfen", "Alles gut.", "100 Byte", entries=(
        LogEntry("1.1", INFO, "Gewählt.", explanations=("Block: 512 Byte.",)),
    ))
    hints = LogStep(2, "Laufwerkstabelle auswerten", "1 Laufwerk.", "$0500–$05DF", entries=(
        LogEntry("2.1", INFO, "Slot 0: übernommen.", "$0500 · Byte $00", LogTarget("slot", 0)),
        LogEntry("2.2", HINT, "Slot 1: Hinweis.", "", LogTarget("slot", 1)),
        LogEntry("2.3", HINT, "Slot 2: Hinweis."),
    ))
    failed = LogStep(3, "Partitionstabelle lesen", "Fehlerhaft.", own_severity=ERROR, entries=(
        LogEntry("3.1", ERROR, "Abbruch."),
    ))
    return AnalysisLog("a.dhd", tmp_path / "a.dhd", OPENED_AT, True, (ok, hints, failed))


# --- US1 -------------------------------------------------------------------

def test_set_log_builds_tree_and_header(tmp_path: Path) -> None:
    app()
    view = AnalysisLogView()
    log = sample_log(tmp_path)
    view.set_log(log)

    assert view.log() is log
    assert [view.tree.headerItem().text(column) for column in range(5)] == [
        "Nr.", "Stufe", "Schritt", "Anzeigen in", "Werte",
    ]
    assert view.tree.topLevelItemCount() == 3
    first = view.tree.topLevelItem(0)
    assert first.text(0) == "1" and first.text(2) == "Datei prüfen: Alles gut." and first.text(4) == "100 Byte"
    assert first.childCount() == 1 and first.child(0).text(0) == "1.1"
    assert "Block: 512 Byte." in first.child(0).toolTip(2)
    assert "a.dhd" in view.header_label.text() and str(tmp_path) in view.header_label.text()
    assert view.tree.wordWrap()


def test_clear_shows_empty_message_and_disables_buttons(tmp_path: Path) -> None:
    app()
    view = AnalysisLogView()
    assert view.header_label.text() == EMPTY_MESSAGE
    assert not view.copy_button.isEnabled() and not view.save_button.isEnabled()

    view.set_log(sample_log(tmp_path))
    assert view.copy_button.isEnabled() and view.save_button.isEnabled()

    view.clear()
    assert view.log() is None and view.tree.topLevelItemCount() == 0
    assert view.header_label.text() == EMPTY_MESSAGE
    assert not view.copy_button.isEnabled() and not view.save_button.isEnabled()


def test_expand_and_collapse_all(tmp_path: Path) -> None:
    app()
    view = AnalysisLogView()
    view.set_log(sample_log(tmp_path))
    view.expand_button.click()
    assert all(view.tree.topLevelItem(i).isExpanded() for i in range(3))
    view.collapse_button.click()
    assert not any(view.tree.topLevelItem(i).isExpanded() for i in range(3))


def test_number_column_fits_the_longest_entry_number(tmp_path: Path) -> None:
    app()
    view = AnalysisLogView()
    view.set_log(sample_log(tmp_path))
    assert view.tree.columnWidth(0) >= 70

    view.tree.setIndentation(30)   # Windows 11 style
    entries = (LogEntry("10.123", INFO, "Text."),)
    view.set_log(AnalysisLog("a.dhd", tmp_path / "a.dhd", OPENED_AT, True,
                             (LogStep(10, "Titel", "Ergebnis.", entries=entries),)))
    needed = view.tree.fontMetrics().horizontalAdvance("10.123")
    assert view.tree.columnWidth(0) >= 60 + needed + 10


# --- US2 -------------------------------------------------------------------

def test_severity_text_colors_counts_and_initial_expansion(tmp_path: Path) -> None:
    app()
    view = AnalysisLogView()
    view.set_log(sample_log(tmp_path))

    ok, hints, failed = (view.tree.topLevelItem(i) for i in range(3))
    assert ok.text(1) == "Info" and hints.text(1) == "Hinweis" and failed.text(1) == "Fehler"
    assert not ok.icon(1).isNull()
    assert hints.foreground(2).color() == HINT_COLOR
    assert failed.foreground(2).color() == ERROR_COLOR
    assert hints.text(2).startswith("Laufwerkstabelle auswerten (2 Hinweise): ")
    assert failed.text(2).startswith("Partitionstabelle lesen (1 Fehler): ")
    assert ok.text(2) == "Datei prüfen: Alles gut."
    assert not ok.isExpanded() and not hints.isExpanded() and failed.isExpanded()


# --- US4 -------------------------------------------------------------------

def test_double_click_and_context_menu_emit_targets(tmp_path: Path) -> None:
    app()
    view = AnalysisLogView()
    view.set_log(sample_log(tmp_path))
    received = []
    view.target_activated.connect(received.append)
    hints = view.tree.topLevelItem(1)

    view.tree.itemDoubleClicked.emit(hints.child(0), 2)
    view.tree.itemDoubleClicked.emit(hints.child(2), 2)   # no target
    view.tree.itemDoubleClicked.emit(hints, 2)            # step: no target
    assert received == [LogTarget("slot", 0)]

    menu = view.context_menu_for(hints.child(1))
    action = menu.actions()[0]
    assert action.text() == "Anzeigen" and action.isEnabled()
    action.trigger()
    assert received[-1] == LogTarget("slot", 1)
    assert not view.context_menu_for(hints.child(2)).actions()[0].isEnabled()

    assert SHOW_TOOLTIP in hints.child(0).toolTip(2)
    assert SHOW_TOOLTIP not in hints.child(2).toolTip(2)


# --- US5 -------------------------------------------------------------------

def test_copy_puts_whole_log_on_clipboard(tmp_path: Path) -> None:
    app()
    view = AnalysisLogView()
    log = sample_log(tmp_path)
    view.set_log(log)
    view.collapse_button.click()
    QGuiApplication.clipboard().clear()

    view.copy_button.click()
    assert QGuiApplication.clipboard().text() == log_to_text(log)

    QGuiApplication.clipboard().clear()
    view.copy_shortcut.activated.emit()
    assert QGuiApplication.clipboard().text() == log_to_text(log)


def test_save_to_file_writes_utf8(tmp_path: Path) -> None:
    app()
    view = AnalysisLogView()
    log = sample_log(tmp_path)
    view.set_log(log)
    target = tmp_path / "out.md"

    assert view.save_to_file(target)
    assert target.read_text(encoding="utf-8") == log_to_markdown(log)
    assert view.suggested_path() == tmp_path / "a_analyse.md"

    without_suffix = tmp_path / "bericht"
    assert view.save_to_file(without_suffix)
    assert (tmp_path / "bericht.md").read_text(encoding="utf-8") == log_to_markdown(log)


def test_save_dialog_suggestion_cancel_and_error(tmp_path: Path, monkeypatch) -> None:
    app()
    view = AnalysisLogView()
    view.set_log(sample_log(tmp_path))
    calls = []
    warnings = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *args, **kwargs: warnings.append(args))

    def cancelled(*args, **kwargs):
        calls.append(args)
        return "", ""

    monkeypatch.setattr(QFileDialog, "getSaveFileName", cancelled)
    assert view.save_to_file() is False
    assert calls[0][2] == str(tmp_path / "a_analyse.md")
    assert "*.md" in calls[0][3]
    assert warnings == []

    monkeypatch.setattr(QFileDialog, "getSaveFileName",
                        lambda *args, **kwargs: (str(tmp_path / "missing" / "x.txt"), ""))
    assert view.save_to_file() is False
    assert len(warnings) == 1 and "x.txt" in warnings[0][2]


def test_entries_with_target_are_recognisable(tmp_path: Path) -> None:
    app()
    view = AnalysisLogView()
    view.set_log(sample_log(tmp_path))
    hints = view.tree.topLevelItem(1)
    with_target, without_target = hints.child(0), hints.child(2)

    assert with_target.text(3) == "→ DevBlock"
    assert with_target.foreground(3).color() == LINK_COLOR
    assert with_target.font(3).underline()
    assert without_target.text(3) == ""
    assert hints.text(3) == ""
    assert view.jump_hint.text() == JUMP_HINT

    view._on_item_entered(with_target, 2)
    assert view.tree.viewport().cursor().shape() == Qt.CursorShape.PointingHandCursor
    view._on_item_entered(without_target, 2)
    assert view.tree.viewport().cursor().shape() == Qt.CursorShape.ArrowCursor

    view._on_item_entered(with_target, 2)
    view.tree.viewportEntered.emit()
    assert view.tree.viewport().cursor().shape() == Qt.CursorShape.ArrowCursor


def test_target_labels_name_the_view() -> None:
    app()
    view = AnalysisLogView()
    entries = tuple(
        LogEntry(f"1.{n}", INFO, "x", target=LogTarget(kind, 0))
        for n, kind in enumerate(("slot", "field", "partition", "disk"), start=1)
    )
    view.set_log(AnalysisLog("a.dhd", Path("a.dhd"), OPENED_AT, True, (LogStep(1, "T", "R", entries=entries),)))
    step = view.tree.topLevelItem(0)
    assert [step.child(n).text(3) for n in range(4)] == ["→ DevBlock", "→ DevBlock", "→ Partitionen", "→ Grafik"]


def test_show_button_follows_selection(tmp_path: Path) -> None:
    app()
    view = AnalysisLogView()
    assert not view.show_button.isEnabled()
    view.set_log(sample_log(tmp_path))
    received = []
    view.target_activated.connect(received.append)
    hints = view.tree.topLevelItem(1)
    assert not view.show_button.isEnabled()

    hints.child(2).setSelected(True)
    assert not view.show_button.isEnabled()
    view.tree.clearSelection()
    hints.child(1).setSelected(True)
    assert view.show_button.isEnabled()
    view.show_button.click()
    assert received == [LogTarget("slot", 1)]

    view.clear()
    assert not view.show_button.isEnabled()
