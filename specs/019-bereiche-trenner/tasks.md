---

description: "Task list for feature 019"
---

# Tasks: Ziehbarer Trenner zwischen oberem und unterem Bereich

**Input**: Design documents from `/specs/019-bereiche-trenner/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/area-splitter.md, quickstart.md

**Tests**: Ja. Wie in den bisherigen Features werden automatische Tests (pytest, Qt offscreen) mitgeführt; FR-001 bis FR-008 und SC-002 bis SC-005 sind prüfbar formuliert.

**Analyse-Log (Spec 017)**: geprüft, nicht betroffen (spec.md FR-010, plan.md Constitution Check). Es gibt keine Aufgabe für `analysis_log.py` oder `tests/test_analysis_log.py`. T017 prüft nur, dass die Sprünge aus dem Log weiter funktionieren.

## Format: `[ID] [P?] [Story] Description`

## Phase 1: Setup

Keine Aufgaben, die bestehende Struktur reicht.

## Phase 2: Foundational (Rechenlogik)

**Purpose**: Reine Größenberechnung, die beide User Stories brauchen.

- [X] T001 [P] Tests für `split_sizes` und `group_for` in tests/test_area_split.py: Standardwert Tabellen (Gesamthöhe 678 → (320, 358)), Standardwert Analyse (678 → (407, 271), Anteil 0,6 gerundet), gemerkter Wert Tabellen (Pixel) und Analyse (Anteil), Begrenzung durch `top_min` und durch `bottom_min`, zu niedriges Fenster (Mindesthöhe oben gewinnt), Summe immer gleich `total` (data-model.md „Berechnung“, „Reitergruppe“)
- [X] T002 Modul src/cmd_partitionscout/area_split.py anlegen: Konstanten `GROUP_TABLES`, `GROUP_ANALYSIS`, `DEFAULT_TABLES_TOP_HEIGHT = 320`, `DEFAULT_ANALYSIS_RATIO = (3, 2)`, `GROUP_STRETCH` (Tabellen (0, 1), Analyse (3, 2)) sowie `group_for(is_analysis: bool)` und `split_sizes(group, total, stored, top_min, bottom_min) -> tuple[int, int]` nach data-model.md „Berechnung“, ohne Qt-Widgets; T001 grün

**Checkpoint**: `pytest tests/test_area_split.py` grün.

## Phase 3: User Story 1 – Aufteilung per Maus ändern (P1) 🎯 MVP

**Goal**: Zwischen Reitern und Datenträgeransicht liegt ein ziehbarer Trenner. Die 320-px-Grenze ist keine feste Grenze mehr, beide Bereiche behalten eine Mindesthöhe, und die Startaufteilung bei „Partitionen“ ist wie bisher.

**Independent Test**: Fenster 1000 × 700 offscreen anzeigen: oben 320 px; `area_splitter.moveSplitter(500, 1)` → oben deutlich über 320 px, unten entsprechend kleiner; extremes Ziehen hält beide Mindesthöhen ein.

### Tests

- [X] T003 [US1] Test `test_main_window_places_partition_table_above_disk_view` umstellen: `centralWidget() is area_splitter`, Ausrichtung vertikal, `count() == 2`, `widget(0) is top_tabs`, `widget(1) is bottom_area`, dessen Layout enthält `disk_view` vor `partition_legend` (contracts/area-splitter.md „Layout Contract“) in tests/test_partition_table_view.py
- [X] T004 [P] [US1] Test `test_upper_area_has_partition_and_devblock_tabs` anpassen: statt `maximumHeight() == 320` nach `show()` und `processEvents()` bei 1000 × 700 `top_tabs.height() == 320` prüfen (FR-007, SC-004) in tests/test_main_window.py
- [X] T005 [P] [US1] Test: `area_splitter.childrenCollapsible()` ist `False`, `top_tabs.maximumHeight()` ist `QWIDGETSIZE_MAX`, `disk_view.minimumHeight() == DISK_VIEW_MIN_HEIGHT` (FR-004, FR-005) in tests/test_main_window.py
- [X] T006 [P] [US1] Test: Fenster 1000 × 700 anzeigen, `area_splitter.moveSplitter(500, 1)` → `top_tabs.height() > 320` und `disk_view.height()` kleiner als vorher, Summe beider Bereiche unverändert (FR-003, FR-005, SC-002) in tests/test_main_window.py
- [X] T007 [P] [US1] Test: `moveSplitter(0, 1)` → `top_tabs.height() >= top_tabs.minimumSizeHint().height()`; `moveSplitter(10000, 1)` → `disk_view.height() >= DISK_VIEW_MIN_HEIGHT`; kein Bereich hat Höhe 0 (FR-004, SC-005) in tests/test_main_window.py
- [X] T008 [P] [US1] Test: Ziehen ohne geöffnete Projektdatei funktioniert genauso, mit geöffneter Datei (bestehender Testhelfer `_open_file_via_menu`) ebenso; die Legende bleibt unterhalb der Datenträgeransicht sichtbar (Szenario 1.4, Edge Case Legende) in tests/test_main_window.py

### Implementation

- [X] T009 [US1] In src/cmd_partitionscout/main_window.py das `QVBoxLayout` `content_layout` durch `self.area_splitter = QSplitter(Qt.Orientation.Vertical)` als zentrales Widget ersetzen; `self.bottom_area` (QWidget, QVBoxLayout ohne Ränder und Abstand, darin `disk_view` und `partition_legend`) als zweites Widget; `setChildrenCollapsible(False)`, `setOpaqueResize(True)`, `setHandleWidth(6)` (research.md R1)
- [X] T010 [US1] In src/cmd_partitionscout/main_window.py `top_tabs.setMaximumHeight(...)` entfernen und `TOP_AREA_MAX_HEIGHT` durch `area_split.DEFAULT_TABLES_TOP_HEIGHT` ersetzen; Konstante `DISK_VIEW_MIN_HEIGHT = 134` einführen und `disk_view.setMinimumHeight(DISK_VIEW_MIN_HEIGHT)` setzen (research.md R2)
- [X] T011 [US1] In src/cmd_partitionscout/main_window.py `showEvent` überschreiben: beim ersten Anzeigen `_apply_split(group)` aufrufen, das mit `area_split.split_sizes` (Gesamthöhe = Summe von `area_splitter.sizes()`, `top_min` = `top_tabs.minimumSizeHint().height()`, `bottom_min` = `bottom_area.minimumSizeHint().height()`) die Größen per `setSizes` und die Streckfaktoren aus `GROUP_STRETCH` setzt (data-model.md „Berechnung“; research.md R4)

**Checkpoint**: T003–T008 grün; manuell quickstart.md Schritte 1–4.

## Phase 4: User Story 2 – Getrennte Aufteilung für „Analyse“ (P2)

**Goal**: Die Gruppen „Partitionen/DevBlock“ und „Analyse“ merken ihre gezogene Aufteilung getrennt bis zum Beenden; Startwerte wie bisher.

**Independent Test**: Bei „Partitionen“ ziehen (Position A), zu „Analyse“ wechseln (3 : 2), dort ziehen (Position B), mehrfach wechseln: A und B bleiben je Gruppe erhalten; „DevBlock“ teilt A.

### Tests

- [X] T012 [US2] Test `test_upper_area_grows_while_analysis_is_active` umstellen: `maximumHeight`-Prüfungen entfernen; bei „Analyse“ `top_tabs.height() > 320` und Verhältnis oben : unten ≈ 3 : 2 (±1 px); zurück zu „DevBlock“ wieder `top_tabs.height() == 320` (FR-007, SC-004) in tests/test_main_window.py
- [X] T013 [P] [US2] Test: bei „Partitionen“ `moveSplitter(450, 1)`, zu „DevBlock“ → unverändert 450; zu „Analyse“ → 3 : 2; dort `moveSplitter(200, 1)`; zurück zu „Partitionen“ → 450; wieder „Analyse“ → gleiches Verhältnis wie nach dem Ziehen (FR-006, SC-003, contracts/area-splitter.md „Interaction Contract“) in tests/test_main_window.py
- [X] T014 [P] [US2] Test: nach dem Ziehen Projektdatei schließen und erneut öffnen → Aufteilungen beider Gruppen unverändert; ein neues `MainWindow` beginnt wieder mit 320 px bzw. 3 : 2 (FR-008, Szenarien 2.5/2.6) in tests/test_main_window.py
- [X] T015 [P] [US2] Test: `setSizes` und Fenster-Größenänderung (`resize`) ändern den gemerkten Wert nicht (`_stored_split` bleibt `None` ohne `splitterMoved`); nach Vergrößern des Fensters bei „Partitionen“ bleibt die Höhe oben gleich (research.md R3/R4) in tests/test_main_window.py

### Implementation

- [X] T016 [US2] In src/cmd_partitionscout/main_window.py `_stored_split = {GROUP_TABLES: None, GROUP_ANALYSIS: None}` und `_current_group` anlegen (data-model.md „Aufteilung (`MainWindow._stored_split`)“); `area_splitter.splitterMoved` mit einem Slot verbinden, der für die aktive Gruppe den Wert setzt: Tabellen = `sizes()[0]` in Pixeln, Analyse = `sizes()[0] / sum(sizes())` (data-model.md „Reitergruppe“)
- [X] T017 [US2] In src/cmd_partitionscout/main_window.py `_update_top_area_height` und `ANALYSIS_STRETCH` entfernen; `top_tabs.currentChanged` stattdessen mit `_on_top_tab_changed` verbinden: `area_split.group_for(...)` bestimmen, bei gleicher Gruppe nichts tun, sonst `_current_group` setzen und `_apply_split` aufrufen; prüfen, dass `_on_log_target` (Sprung aus dem Analyse-Log) darüber die Aufteilung des Zielreiters erhält (Edge Case Sprung)

**Checkpoint**: T012–T015 grün; manuell quickstart.md Schritte 5–9.

## Phase 5: Polish & Cross-Cutting Concerns

- [X] T018 Alle Verweise auf `TOP_AREA_MAX_HEIGHT`, `ANALYSIS_STRETCH`, `content_layout` und `_update_top_area_height` in src/ und tests/ per `grep` prüfen und entfernen
- [X] T019 Gesamte Testsuite laufen lassen: `QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest` (quickstart.md)
- [X] T020 README.md prüfen und, falls die Bedienung des Hauptfensters dort beschrieben ist, den ziehbaren Trenner ergänzen
- [X] T021 Status in specs/019-bereiche-trenner/spec.md auf „Implemented“ setzen

## Dependencies & Execution Order

- Phase 2 (T001 → T002) blockiert beide Stories, weil `split_sizes` in T011 und T017 gebraucht wird.
- US1 (T003–T011) vor US2: US2 baut auf `area_splitter` und `_apply_split` aus T009/T011 auf.
- Innerhalb einer Story: zuerst die Tests (sie schlagen fehl), dann die Implementierung.
- T009 → T010 → T011 und T016 → T017 nacheinander (alles in main_window.py).
- Polish nach beiden Stories.

## Parallel Example

```text
# Phase 2:
T001 (tests/test_area_split.py) parallel zu den Vorbereitungen in tests/test_main_window.py

# US1 – Tests, sobald T003 umgestellt ist:
T004, T005, T006, T007, T008   (verschiedene Testfunktionen, eine Datei: nacheinander schreiben, unabhängig voneinander)

# US2 – Tests:
T013, T014, T015
```

[P] bedeutet hier: fachlich unabhängig. Liegen Aufgaben in derselben Datei, werden sie trotzdem nacheinander bearbeitet.

## Implementation Strategy

1. **MVP**: Phase 2 + US1. Der Trenner ist ziehbar, die Grenze ist weg, die Startaufteilung stimmt. Weil `content_layout` mit T009 wegfällt, wird `_update_top_area_height` bis T017 übergangsweise auf `_apply_split` umgeleitet, damit „Analyse“ weiter 3 : 2 bekommt.
2. **US2**: Aufteilung je Gruppe merken, alte Automatik ersetzen.
3. **Polish**: Aufräumen, Gesamttest, README, Status.
