# Tasks: Lesbare Tooltips der Partitionsblöcke

**Input**: Design documents from `/specs/011-fix-partition-tooltip/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/partition-tooltip.md, quickstart.md

**Tests**: Gefordert durch FR-006 (Regressionstest). Tests werden zuerst geschrieben und müssen vor der Korrektur fehlschlagen.

## Format: `[ID] [P?] [Story] Description`

## Phase 1: Setup

Keine Setup-Aufgaben: bestehende Projektstruktur, keine neuen Abhängigkeiten.

## Phase 2: Foundational

Keine blockierenden Voraussetzungen.

## Phase 3: User Story 1 - Partitionsdetails im Tooltip lesen (Priority: P1) 🎯 MVP

**Goal**: Tooltips der Partitionsblöcke und freien Bereiche werden mit den Standard-Tooltip-Farben des Systems und lesbar angezeigt.

**Independent Test**: `pytest tests/test_partition_bar.py` — die neuen Tooltip-Tests prüfen das gerenderte Tooltip-Label (Hintergrund = `ToolTipBase`, Kontrast ≥ 4,5:1).

### Tests for User Story 1

- [X] T001 [US1] Hilfsfunktionen `show_tooltip(bar, index)` (sendet `QHelpEvent`, liefert den sichtbaren `QTipLabel` aus `QApplication.topLevelWidgets()`) und `contrast_ratio(color_a, color_b)` (WCAG-Formel) in tests/test_partition_bar.py ergänzen
- [X] T002 [US1] Test `test_tooltip_uses_system_tooltip_colors` in tests/test_partition_bar.py: für Partitionsblock und freien Bereich von `DRIVE56` sowie den gekürzten Block von `EMPTY_X64SC` ist die häufigste Pixelfarbe des gegrabbten Tooltips gleich `QApplication.palette().color(ToolTipBase)`, nicht schwarz, Text-Pixel in `ToolTipText` vorhanden und Kontrast ≥ 4,5:1 (FR-001–FR-003, Contract partition-tooltip.md)
- [X] T003 [US1] Test `test_disk_view_stylesheets_do_not_reach_tooltip` in tests/test_partition_bar.py: `PartitionBarWidget.styleSheet()` ist leer und das Stylesheet des Platzhalters enthält nur Regeln mit Selektor `#diskPlaceholder` (Invariante aus contracts/partition-tooltip.md; data-model.md `DiskPlaceholderWidget.styleSheet`, `PartitionBarWidget.styleSheet`)
- [X] T004 [US1] Test `test_placeholder_keeps_grey_background_and_border` in tests/test_partition_bar.py: Platzhalter ohne Segmente zeigt im Inneren `#d8d8d8` und am Rand `#888888` (FR-005)
- [X] T005 [US1] Tests ausführen und bestätigen, dass T002 und T003 vor der Korrektur fehlschlagen

### Implementation for User Story 1

- [X] T006 [P] [US1] In src/cmd_partitionscout/disk_view.py `DiskPlaceholderWidget` den Objektnamen `diskPlaceholder` setzen und das Stylesheet auf `#diskPlaceholder { background-color: #d8d8d8; border: 1px solid #888888; }` begrenzen (data-model.md `DiskPlaceholderWidget.objectName`, `DiskPlaceholderWidget.styleSheet`)
- [X] T007 [P] [US1] In src/cmd_partitionscout/partition_bar.py den Aufruf `self.setStyleSheet("background: transparent; border: none;")` in `PartitionBarWidget.__init__` entfernen (data-model.md `PartitionBarWidget.styleSheet`)
- [X] T008 [US1] tests/test_partition_bar.py ausführen: alle Tests (neu und bestehend, inkl. `test_tooltip_shows_segment_details`) grün

**Checkpoint**: Tooltips lesbar, Aussehen der Ansicht unverändert.

## Phase 4: Polish & Cross-Cutting Concerns

- [X] T009 Gesamte Testsuite ausführen (`.venv/bin/python -m pytest -q`) gemäß specs/011-fix-partition-tooltip/quickstart.md
- [X] T010 Status in specs/011-fix-partition-tooltip/spec.md auf „Implemented“ setzen

## Dependencies & Execution Order

- T001 → T002, T003, T004 → T005 → T006, T007 → T008 → T009 → T010
- T006 und T007 betreffen verschiedene Dateien und sind parallelisierbar; erst beide zusammen beheben den Fehler (research.md R1).

## Parallel Example: User Story 1

```text
T006 src/cmd_partitionscout/disk_view.py
T007 src/cmd_partitionscout/partition_bar.py
```

## Implementation Strategy

Einzige User Story = MVP. Tests zuerst (rot), dann die zwei Stylesheet-Änderungen (grün), danach Gesamtsuite und manuelle Prüfung laut quickstart.md.
