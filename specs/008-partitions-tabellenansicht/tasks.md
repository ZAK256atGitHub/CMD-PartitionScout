---
description: "Ausführbare Tasks zur Anzeige eingelesener CMD-HD-Partitionen in einer Tabellenansicht"
---

# Tasks: CMD-HD-Partitions-Tabelle

**Input**: Design documents from `specs/008-partitions-tabellenansicht/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/partition-table-view.md`, `quickstart.md`

**Tests**: Qt-GUI-Tests für Tabellenspalten, Reihenfolge, Systemkennzeichnung, Read-Only, Open-Fill, Close-Clear und Fehlerfälle.

**Organization**: Tasks sind nach User Story gruppiert und enthalten Abhängigkeiten und sinnvolle Parallelisierung.

## Format: `[ID] [P?] [Story] Description`

- `[P]`: Parallel ausführbar, wenn keine gemeinsame Datei geändert wird.
- `[US1]`: Partitionstabelle oberhalb der Datenträgeransicht anzeigen.
- `[US2]`: Systempartition eindeutig kennzeichnen.
- `[US3]`: Tabelle beim Öffnen und Schließen aktualisieren.
- `[US4]`: Read-only-Anzeige ohne Interaktion bereitstellen.

## Phase 1: Setup

**Purpose**: Bestehende Partitionsdaten, Datenträgeransicht und Teststruktur bestätigen.

- [X] T001 Run the existing test suite and record the baseline in `tests/test_main_window.py` and `tests/test_partition_table_view.py`.
- [X] T002 Review `VirtualDisk.partition_table_result`, `PartitionTableResult.partitions`, and `PartitionEntry.order` in `src/cmd_partitionscout/disk_model.py` and `src/cmd_partitionscout/partition_model.py`.
- [X] T003 Review the current `DiskView` placement and `MainWindow` central widget structure in `src/cmd_partitionscout/disk_view.py` and `src/cmd_partitionscout/main_window.py`.

## Phase 2: Foundational

**Purpose**: Datenmapping und read-only Tabellenbasis bereitstellen.

- [X] T004 Create `PartitionRowView` mapping existing `PartitionEntry` fields to table values in `src/cmd_partitionscout/partition_table_view.py` according to `specs/008-partitions-tabellenansicht/data-model.md`.
- [X] T005 Create the read-only `PartitionTableView` with fixed columns `Partitions-ID`, `Name`, `Typ`, `Startposition`, `Größe`, `Systempartition` in `src/cmd_partitionscout/partition_table_view.py`.
- [X] T006 [P] Create unit-test fixtures for empty, mixed, identical-name, and system-partition data in `tests/test_partition_table_view.py`.
- [X] T007 Implement original-entry-order mapping using `PartitionEntry.order` without sorting or renumbering in `src/cmd_partitionscout/partition_table_view.py`.
- [X] T008 Implement text system marking `Ja - System` or `Nein` without color-only differentiation in `src/cmd_partitionscout/partition_table_view.py`.

**Checkpoint**: Read-only table model and fixed row mapping are ready.

## Phase 3: User Story 1 - Partitionstabelle anzeigen (Priority: P1) 🎯 MVP

**Goal**: Eine Tabelle oberhalb der grafischen Datenträgerdarstellung mit allen gültigen Partitionsdaten anzeigen.

**Independent Test**: Eine Partitionstabelle mit mehreren Einträgen bereitstellen und prüfen, dass alle sechs Spalten und alle gültigen Zeilen angezeigt werden.

### Tests for User Story 1

- [X] T009 [US1] Add GUI tests for table creation, fixed six-column layout, row count, and original order in `tests/test_partition_table_view.py`.
- [X] T010 [US1] Add tests for ID, name, type, start, size, and system value mapping in `tests/test_partition_table_view.py`.
- [X] T011 [US1] Run `QT_QPA_PLATFORM=offscreen pytest -q tests/test_partition_table_view.py tests/test_main_window.py` and confirm US1 tests fail before implementation.

### Implementation for User Story 1

- [X] T012 [US1] Implement the `PartitionTableView` widget and fixed headers in `src/cmd_partitionscout/partition_table_view.py`.
- [X] T013 [US1] Implement row population from `PartitionTableResult.partitions` in `src/cmd_partitionscout/partition_table_view.py`.
- [X] T014 [US1] Place `PartitionTableView` above `DiskView` in the central `MainWindow` layout in `src/cmd_partitionscout/main_window.py`.
- [X] T015 [US1] Run `QT_QPA_PLATFORM=offscreen pytest -q tests/test_partition_table_view.py tests/test_main_window.py` and verify US1 tests pass.

**Checkpoint**: The table is visible above the disk view and shows all valid partition rows without sorting.

## Phase 4: User Story 2 - Systempartition eindeutig kennzeichnen (Priority: P1)

**Goal**: Die Systempartition textlich sichtbar kennzeichnen, ohne Auswahl oder farbabhängige Darstellung.

**Independent Test**: Eine Tabelle mit Partition 0 und weiteren Einträgen anzeigen und ausschließlich die erste Zeile als `Ja - System` prüfen.

### Tests for User Story 2

- [X] T016 [US2] Add GUI tests for `Ja - System` on `is_system_partition=True` and `Nein` for all other rows in `tests/test_partition_table_view.py`.
- [X] T017 [US2] Add a test that the system label is visible without row selection in `tests/test_partition_table_view.py`.
- [X] T018 [US2] Run `QT_QPA_PLATFORM=offscreen pytest -q tests/test_partition_table_view.py tests/test_main_window.py` and confirm US2 tests before implementation.

### Implementation for User Story 2

- [X] T019 [US2] Add the text-based system column mapping and no-selection visual state in `src/cmd_partitionscout/partition_table_view.py`.
- [X] T020 [US2] Ensure only `is_system_partition=True` creates `Ja - System` in `src/cmd_partitionscout/partition_table_view.py`.
- [X] T021 [US2] Run `QT_QPA_PLATFORM=offscreen pytest -q tests/test_partition_table_view.py tests/test_main_window.py` and verify US2 tests pass.

**Checkpoint**: Systempartition is textually marked and no other row is marked.

## Phase 5: User Story 3 - Tabelle beim Öffnen und Schließen aktualisieren (Priority: P1)

**Goal**: Beim Öffnen bestehende Partitiondaten anzeigen und beim Schließen alle Zeilen entfernen.

**Independent Test**: Datei mit Partitionen öffnen, Zeilen prüfen, schließen, Leertabelle prüfen und Wiederöffnung mit Ersatzdaten testen.

### Tests for User Story 3

- [X] T022 [US3] Add GUI tests for open-fills-table and close-clears-table behavior in `tests/test_main_window.py` and `tests/test_partition_table_view.py`.
- [X] T023 [US3] Add a replacement test that reopening a file removes prior partition rows completely in `tests/test_main_window.py`.
- [X] T024 [US3] Run `QT_QPA_PLATFORM=offscreen pytest -q tests/test_main_window.py tests/test_partition_table_view.py` and confirm US3 tests fail before implementation.

### Implementation for User Story 3

- [X] T025 [US3] Connect successful open partition data to `PartitionTableView.set_partitions(...)` in `src/cmd_partitionscout/main_window.py`.
- [X] T026 [US3] Connect close handling to `PartitionTableView.clear()` in `src/cmd_partitionscout/main_window.py`.
- [X] T027 [US3] Ensure replacement updates remove prior rows completely in `src/cmd_partitionscout/partition_table_view.py`.
- [X] T028 [US3] Run `QT_QPA_PLATFORM=offscreen pytest -q tests/test_main_window.py tests/test_partition_table_view.py` and verify US3 tests pass.

**Checkpoint**: Open fills the table, close clears it, and reopening replaces prior rows.

## Phase 6: User Story 4 - Anzeige ohne Interaktion (Priority: P2)

**Goal**: Die Tabelle read-only machen und keine Auswahl-, Sortier-, Filter- oder Bearbeitungsaktion anbieten.

**Independent Test**: Tabelle erstellen und prüfen, dass Zellen nicht editierbar sind und keine Selection-/Sortier-/Context-Aktion aktiv ist.

### Tests for User Story 4

- [X] T029 [US4] Add a GUI test that every table item is read-only in `tests/test_partition_table_view.py`.
- [X] T030 [US4] Add a GUI test that no sorting, filtering, selection, context menu, or double-click behavior is exposed in `tests/test_partition_table_view.py`.
- [X] T031 [US4] Run `QT_QPA_PLATFORM=offscreen pytest -q tests/test_partition_table_view.py` and verify US4 behavior.

### Implementation for User Story 4

- [X] T032 [US4] Configure table cells as read-only and disable sorting/filter/search UI in `src/cmd_partitionscout/partition_table_view.py`.
- [X] T033 [US4] Disable selection/highlighting and keep partition IDs as read-only data keys in `src/cmd_partitionscout/partition_table_view.py`.
- [X] T034 [US4] Run `QT_QPA_PLATFORM=offscreen pytest -q tests/test_partition_table_view.py tests/test_main_window.py` and verify US4 tests pass.

**Checkpoint**: Table is read-only and provides no selection or mutation surface.

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Regression, Fehlerfälle, Layout und abschließende Akzeptanzvalidierung.

- [X] T035 [P] Verify empty, invalid, and mixed partition data produce no invalid table rows in `tests/test_partition_table_view.py`.
- [X] T036 Run the complete offscreen test suite with `QT_QPA_PLATFORM=offscreen pytest -q` from the repository root.
- [X] T037 Verify existing CMD-HD marker, disk view, open/close, window size, and partition table layout remain compatible in `tests/test_main_window.py` and `tests/test_partition_table_view.py`.
- [X] T038 Verify every acceptance criterion and mark all tasks complete in `specs/008-partitions-tabellenansicht/tasks.md`.

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1**: No dependencies; T001-T003 start immediately.
- **Phase 2**: Depends on Phase 1 and provides the table mapping foundation.
- **Phase 3**: Depends on T004-T008 and provides the MVP table.
- **Phase 4**: Depends on US1 row model and is independent of open/close integration.
- **Phase 5**: Depends on US1 and existing partition table state.
- **Phase 6**: Depends on US1 table widget and may proceed after US2/US3.
- **Phase 7**: Depends on T034 and all prior implementation.

### User Story Dependencies

- **US1**: No dependency on US2-US4 after foundation.
- **US2**: Depends on US1 row rendering.
- **US3**: Depends on US1 table and existing open/close paths.
- **US4**: Depends on US1 table widget and adds read-only constraints.

### Within Each User Story

- US1 tests precede table implementation.
- US2 tests precede system marking implementation.
- US3 tests precede open/close integration.
- US4 tests precede read-only configuration.
- T004-T008 foundation tasks should remain sequential where they share table model/source files.

## Parallel Opportunities

- T006 and T004/T005 affect separate test/source files and may run in parallel after T001-T003.
- T009-T011 share test files and must remain sequential.
- T016-T018 share `tests/test_partition_table_view.py` and must remain sequential.
- T022-T023 share test files and must remain sequential in their affected flow.
- T029-T031 share `tests/test_partition_table_view.py` and must remain sequential.
- T035 and T036 may run in parallel after implementation because one is error fixture verification and one is the full suite.
- T012-T014, T019-T020, T025-T027, and T032-T033 share source files and remain sequential.

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete T001-T008 foundation.
2. Complete T009-T011 table tests.
3. Complete T012-T014 table implementation.
4. Run T015 and stop for US1 validation.

### Incremental Delivery

1. Deliver read-only table and fixed columns.
2. Add system partition text marking.
3. Add open/close fill/clear updates.
4. Complete read-only behavior and all regressions.

## Phase 8: Convergence

- [X] T039 Add GUI tests in `tests/test_main_window.py` that open a DHD file with a valid CMD-HD signature and partition table via `Datei > Öffnen` and assert the filled table, that closing empties it, and that opening a second file replaces all rows per US3/AC1-3, T022, T023 (partial)
- [X] T040 Add a GUI test in `tests/test_partition_table_view.py` asserting that sorting is disabled, the selection mode is `NoSelection`, no context-menu policy is set, and a double-click edits nothing per US4, FR-013, T030 (partial)
- [X] T041 Set `Qt.FocusPolicy.NoFocus` on `PartitionTableView` in `src/cmd_partitionscout/partition_table_view.py` so that clicking a cell draws no current-item focus frame, which counts as highlighting, per US4/AC1, FR-013 (partial)
