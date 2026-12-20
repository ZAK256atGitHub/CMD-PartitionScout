---

description: "Task list for feature 016"
---

# Tasks: Zweizeilige Legende mit Tooltips

**Input**: Design documents from `/specs/016-legende-zweizeilig/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/legend.md

**Tests**: Ja – wie in den bisherigen Features werden automatische Tests (pytest, Qt offscreen) mitgeführt; die Success Criteria SC-001 bis SC-003 sind prüfbar formuliert.

## Format: `[ID] [P?] [Story] Description`

## Phase 1: Setup

Keine Aufgaben: bestehende Struktur reicht.

## Phase 2: Foundational

- [X] T001 `PARTITION_LEGEND_ENTRIES` (9 Partitionstypen), `AREA_LEGEND_ENTRIES` (4 Bereiche) und `LEGEND_ROWS` einführen; `LEGEND_ENTRIES` als Verkettung beider Zeilen in bisheriger Reihenfolge (data-model.md `Legendenpunkt.Zeile`, `Legendenpunkt.Bezeichnung`, `Legendenpunkt.Farbe`; contracts/legend.md) in src/cmd_partitionscout/partition_layout.py

## Phase 3: User Story 1 – Legende in zwei Zeilen (P1) 🎯 MVP

**Goal**: Legende in genau 2 Zeilen (Partitionstypen / besondere Bereiche), unveränderte Farben und Schraffuren, keine Mindestbreite.

**Independent Test**: `PartitionLegendWidget` mit 1200 px Breite: `entry_rects()` liefert 9 Rechtecke in Zeile 1 und 4 in Zeile 2; Höhe entspricht 2 Zeilen; `minimumSizeHint().width() == 0`.

### Tests

- [X] T002 [P] [US1] Tests: `LEGEND_ROWS` hat 2 Zeilen mit 9 bzw. 4 Einträgen, `LEGEND_ENTRIES == LEGEND_ROWS[0] + LEGEND_ROWS[1]`, bestehender Test zu 13 Einträgen bleibt grün in tests/test_partition_layout.py
- [X] T003 [P] [US1] Tests: `rows()`; `entry_rects()` – Zeile 1 oberhalb Zeile 2, Einträge je Zeile von links nach rechts ohne Überlappung; `sizeHint().width()` ≤ 65 % der Breite der früheren einzeiligen Legende (SC-002) und ≤ 800 px bei Standardschrift; Höhe von `sizeHint`/`minimumSizeHint` = 2 Zeilen; bei 200 px Breite bleibt die Höhe gleich; `minimumSizeHint().width() == 0` in tests/test_partition_bar.py

### Implementation

- [X] T004 [US1] `PartitionLegendWidget`: `rows()`, `_row_height()`, `entry_rects()` (data-model.md Trefferrechteck), `sizeHint` (Breite der breiteren Zeile + Ränder, Höhe 2 Zeilen), `minimumSizeHint` (Breite 0, Höhe 2 Zeilen) und `paintEvent` auf zwei Zeilen umstellen; Farbfelder und `LEGEND_HATCHES` unverändert in src/cmd_partitionscout/partition_bar.py
- [X] T005 [US1] Prüfen, dass Ein-/Ausblenden in src/cmd_partitionscout/main_window.py unverändert funktioniert (tests/test_main_window.py ausführen, ggf. Erwartungen an die Legendenhöhe anpassen)

**Checkpoint**: US1 vollständig und testbar.

## Phase 4: User Story 2 – Tooltip je Legendenpunkt (P1)

**Goal**: Jeder Legendenpunkt zeigt beim Verweilen Bezeichnung und Beschreibung laut spec.md FR-005; außerhalb der Punkte kein Tooltip; Klicks wirkungslos, kein Fokus.

**Independent Test**: Für alle 13 Bezeichnungen liefert `entry_at` auf Farbfeld und Text die Bezeichnung und `legend_tooltip(label)` Bezeichnung + Beschreibung; im Abstand zwischen zwei Einträgen liefert `entry_at` `None`.

### Tests

- [X] T006 [P] [US2] Tests: `LEGEND_DESCRIPTIONS` hat für jede Bezeichnung aus `LEGEND_ENTRIES` einen Text; `legend_tooltip` beginnt mit der Bezeichnung, enthält (nach Zusammenfügen der Zeilen) genau die Beschreibung aus spec.md FR-005, keine Zeile > 60 Zeichen; unbekannte Bezeichnung → nur Bezeichnung in tests/test_partition_layout.py
- [X] T007 [P] [US2] Tests: `entry_at` auf Mitte von Farbfeld und Text jedes Eintrags → Bezeichnung; Abstand zwischen zwei Einträgen, linker Rand und rechts neben dem letzten Eintrag → `None`; `QHelpEvent(ToolTip)` auf einem Eintrag wird angenommen, außerhalb ignoriert; Mausklick ändert nichts und `focusPolicy() == NoFocus`; `WA_TransparentForMouseEvents` nicht gesetzt in tests/test_partition_bar.py

### Implementation

- [X] T008 [US2] `LEGEND_DESCRIPTIONS` mit den 13 Texten aus spec.md FR-005 (data-model.md `Legendenpunkt.Beschreibung`) und `legend_tooltip(label)` mit `textwrap.wrap(width=60)` (research.md R3) in src/cmd_partitionscout/partition_layout.py
- [X] T009 [US2] `PartitionLegendWidget`: `WA_TransparentForMouseEvents` entfernen, `entry_at(pos)`, `event()` für `QEvent.Type.ToolTip` wie `PartitionBarWidget.event` (research.md R1), Klassen-Docstring aktualisieren in src/cmd_partitionscout/partition_bar.py

**Checkpoint**: US1 und US2 vollständig.

## Phase 5: Polish & Cross-Cutting Concerns

- [X] T010 Gesamte Testsuite ausführen: `.venv/bin/python -m pytest -q`
- [X] T011 Quickstart-Szenarien aus specs/016-legende-zweizeilig/quickstart.md prüfen (automatisch bzw. per Offscreen-Screenshot der Legende)
- [X] T012 Spec-Status in specs/016-legende-zweizeilig/spec.md auf „Implemented“ setzen

## Dependencies & Execution Order

- T001 → US1 (T002–T005) und US2 (T006–T009).
- US2 baut auf `entry_rects()` aus T004 auf (T009 nach T004).
- Polish nach allen Stories.

## Parallel Opportunities

- US1: T002 und T003 parallel (verschiedene Testdateien).
- US2: T006 und T007 parallel; T008 parallel zu T004 möglich (andere Datei).

## Implementation Strategy

1. T001, dann US1 (MVP: Legende zweizeilig).
2. US2 (Tooltips).
3. Polish.
