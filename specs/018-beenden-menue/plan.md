# Implementation Plan: Menüeintrag „Beenden“ beendet die Anwendung

**Branch**: `nicht erstellt` (Arbeit auf `master`) | **Date**: 2026-12-13 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/018-beenden-menue/spec.md`

## Summary

In `MainWindow.__init__` wird vor „Beenden“ eine Trennlinie eingefügt (`addSeparator`), die Aktion „Beenden“ als `quit_action` gespeichert und ihr Signal `triggered` mit `self.close` verbunden. Damit nimmt „Beenden“ denselben Weg wie das Schließen-Symbol der Titelleiste: `closeEvent` gibt die Projektdatei frei, und weil es das letzte Fenster ist, beendet Qt die Ereignisschleife und `main()` liefert 0. Es gibt kein Tastenkürzel und keine Rückfrage. Der Test aus Spec 002, der „Beenden“ als wirkungslos prüft, wird angepasst. Neue Tests prüfen das Freigeben der Datei und den Exit-Code 0 in einem eigenen Prozess.

## Technical Context

**Language/Version**: Python 3.10 oder neuer

**Primary Dependencies**: PySide6; bestehendes Modul `main_window`

**Storage**: Keine

**Testing**: pytest (Qt offscreen); `tests/test_main_window.py`

**Target Platform**: Linux, Windows, macOS

**Project Type**: Desktop-Anwendung

**Performance Goals**: Beenden sofort (SC-001: unter 1 Sekunde)

**Constraints**: Kein Tastenkürzel (FR-005), keine Rückfrage (FR-003), Beschriftung und Reihenfolge der Einträge unverändert, Trennlinie vor „Beenden“ (FR-007)

**Scale/Scope**: 1 Quellmodul, 1 Testmodul

## Constitution Check

Die Projektverfassung enthält nur Platzhalter und legt keine verbindlichen Regeln fest.

**Vor dem Entwurf:** PASS – deutsche UI-Texte, keine Dateiänderungen, lokale Arbeit auf `master` ohne Commit/Push (CLAUDE.md).

**Analyse-Log (CLAUDE.md, Spec 017):** geprüft, nicht betroffen. Das Beenden ändert weder das Öffnen/Sperren noch einen Schritt der Auswertung in `MainWindow._show_disk_set`; `closeEvent` bleibt unverändert. Kein neuer Log-Eintrag, kein neuer Glossarbegriff, keine Änderung an `tests/test_analysis_log.py` (FR-006).

**Nach dem Entwurf:** PASS – keine neuen Module, ein bestehender Ablauf (`closeEvent`) wird wiederverwendet.

## Project Structure

### Documentation (this feature)

```text
specs/018-beenden-menue/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── quit-action.md
├── checklists/
│   └── requirements.md
└── tasks.md
```

### Source Code (repository root)

```text
src/cmd_partitionscout/
└── main_window.py        # addSeparator(); quit_action = file_menu.addAction("Beenden"); quit_action.triggered → self.close

tests/
└── test_main_window.py   # Spec-002-Test anpassen; neue Tests: Freigabe der Datei, Exit-Code 0 im Unterprozess
```

**Structure Decision**: Bestehende Einzelprojektstruktur; keine neuen Module.

## Complexity Tracking

Keine Verstöße.
