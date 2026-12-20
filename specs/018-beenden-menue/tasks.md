---

description: "Task list for feature 018"
---

# Tasks: Menüeintrag „Beenden“ beendet die Anwendung

**Input**: Design documents from `/specs/018-beenden-menue/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/quit-action.md

**Tests**: Ja – wie in den bisherigen Features werden automatische Tests (pytest, Qt offscreen) mitgeführt; FR-001 bis FR-005, FR-007 und SC-001/SC-002 sind prüfbar formuliert.

**Analyse-Log (Spec 017)**: geprüft, nicht betroffen (spec.md FR-006, plan.md Constitution Check); keine Aufgabe für `analysis_log.py` oder `tests/test_analysis_log.py`.

## Format: `[ID] [P?] [Story] Description`

## Phase 1: Setup

Keine Aufgaben: bestehende Struktur reicht.

## Phase 2: Foundational

Keine Aufgaben: der Ablauf zum Freigeben der Datei (`closeEvent`, Spec 003) existiert bereits.

## Phase 3: User Story 1 – Anwendung über das Menü beenden (P1) 🎯 MVP

**Goal**: „Datei → Beenden“ schließt das Hauptfenster auf demselben Weg wie die Titelleiste, gibt eine geöffnete Projektdatei frei und beendet die Anwendung mit Exit-Code 0, ohne Rückfrage und ohne Tastenkürzel.

**Independent Test**: Projektdatei öffnen, `window.quit_action.trigger()`: Fenster nicht sichtbar, Datei nicht gesperrt; im Unterprozess endet `main()` nach ausgelöstem „Beenden“ mit Exit-Code 0.

### Tests

- [X] T001 [US1] Test `test_application_menu_is_visible_and_actions_are_inactive` (Spec 002) anpassen und in `test_application_menu_is_visible_and_has_file_entries` umbenennen: „Beenden“ nicht mehr auslösen, nur noch prüfen, dass Menüleiste und die drei Einträge vorhanden sind und „Schließen“ ohne Datei den Zustand nicht ändert (contracts/quit-action.md) in tests/test_main_window.py
- [X] T002 [US1] Test: `window.quit_action` ist der letzte Eintrag des Menüs „Datei“, Text „Beenden“, `shortcut().isEmpty()` (FR-005) in tests/test_main_window.py
- [X] T003 [US1] Test: ohne geöffnete Datei `quit_action.trigger()` → Fenster nicht sichtbar, kein `QMessageBox` aufgerufen (FR-003; per monkeypatch auf `QMessageBox.question`/`warning`/`information`) in tests/test_main_window.py
- [X] T004 [US1] Test: Projektdatei öffnen, `quit_action.trigger()` → Fenster nicht sichtbar, Datei nicht mehr gesperrt (`_is_locked_by_other`), `project_file_manager.current_file is None` (data-model.md Zustandsübergang; FR-002, SC-002) in tests/test_main_window.py
- [X] T005 [US1] Test im Unterprozess analog `test_closing_last_window_exits_application`: nach `show()` per `QTimer.singleShot(0, self.quit_action.trigger)` beenden; Exit-Code 0, kein Timeout (FR-001, FR-004, SC-001) in tests/test_main_window.py

### Implementation

- [X] T006 [US1] Aktion „Beenden“ als `self.quit_action` speichern und `self.quit_action.triggered.connect(self.close)` verbinden; kein Tastenkürzel, Reihenfolge der Einträge unverändert (research.md R1, R2) in src/cmd_partitionscout/main_window.py

**Checkpoint**: US1 vollständig und testbar.

## Phase 4: Polish & Cross-Cutting Concerns

- [X] T007 Gesamte Testsuite ausführen: `.venv/bin/python -m pytest -q`
- [X] T008 Quickstart-Szenarien aus specs/018-beenden-menue/quickstart.md prüfen (automatisch; manuelle Prüfung durch den Benutzer)
- [X] T009 Spec-Status in specs/018-beenden-menue/spec.md auf „Implemented“ setzen

## Phase 5: Nachtrag – Trennlinie vor „Beenden“ (FR-007)

- [X] T010 [US1] Tests: Menü-Einträge ohne Trenner weiterhin `Öffnen, Schließen, Beenden`; Aktionen des Menüs `[Eintrag, Eintrag, Trenner, Beenden]`, `actions()[3] is quit_action` (contracts/quit-action.md) in tests/test_main_window.py
- [X] T011 [US1] `file_menu.addSeparator()` direkt vor „Beenden“ in src/cmd_partitionscout/main_window.py
- [X] T012 Gesamte Testsuite ausführen: `.venv/bin/python -m pytest -q`

## Dependencies & Execution Order

- T001–T005 zuerst schreiben; T002–T005 schlagen vor T006 fehl (T001 bleibt grün).
- T006 macht T002–T005 grün.
- Polish (T007–T009) nach T006.
- Nachtrag: T010 vor T011, dann T012.

## Parallel Opportunities

- Keine nennenswerten: alle Tests liegen in derselben Datei, die Implementierung ist eine Änderung in einer Datei.

## Implementation Strategy

1. Tests T001–T005 (rot bis auf T001).
2. T006 (MVP und zugleich vollständiger Umfang).
3. Polish.
