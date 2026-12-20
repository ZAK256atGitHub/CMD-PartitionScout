---
description: "Ausführbare Tasks zur Behebung der Fenstervergrößerung durch die Datenträgerdarstellung"
---

# Tasks: Datenträgerfenster-Fix

**Input**: Design documents from `specs/005-datentraegerfenster-fix/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/window-layout.md`, `contracts/disk-layout-boundary.md`, `quickstart.md`

**Tests**: Qt-GUI- und Layouttests für Fenstergröße, Platzhaltergrenze, Resize und wiederholte Öffnen-/Schließen-Zyklen.

**Organization**: Tasks sind nach US1 bis US4 gruppiert und enthalten Abhängigkeiten sowie echte Parallelisierungsmöglichkeiten.

## Format: `[ID] [P?] [Story] Description`

- `[P]`: Nur bei unabhängigen Dateien und ohne Abhängigkeiten.
- `[US1]`: Fenstergröße beim Öffnen stabil halten.
- `[US2]`: Fenstergröße beim Schließen stabil halten.
- `[US3]`: Mehrfaches Öffnen/Schließen stabil halten.
- `[US4]`: Resize und Layoutgrenzen korrekt halten.

## Phase 1: Setup

**Purpose**: Bestehenden Fehler reproduzieren und Layoutausgang erfassen.

- [X] T001 Run the current test suite and record the baseline in `tests/test_main_window.py` and `tests/test_disk_view.py`.
- [X] T002 Capture the window size and Qt size hints of `MainWindow` and `DiskView` before open/close operations in `tests/test_main_window.py`.

## Phase 2: Root-Cause and Foundational Fix

**Purpose**: Layout-Hints und Pixelberechnung auf Fensterunabhängigkeit vorbereiten.

- [X] T003 Add failing layout tests for capped `pixel_width`, available-width minimum, and no width overflow in `tests/test_disk_view.py`.
- [X] T004 Update `calculate_pixel_width` so minimum and proportional widths never exceed `available_width` in `src/cmd_partitionscout/disk_layout.py`.
- [X] T005 Add a Qt widget-size-hint test that rejects fixed layout hints affecting the window in `tests/test_disk_view.py`.
- [X] T006 Change `DiskPlaceholderWidget` away from fixed-width layout hints and apply only bounded geometry in `src/cmd_partitionscout/disk_view.py`.
- [X] T007 Change `DiskRowWidget` to use available combined width and bounded information/placeholder space in `src/cmd_partitionscout/disk_view.py`.

**Checkpoint**: Layout calculation and placeholder widgets no longer require or propagate excessive widths.

## Phase 3: User Story 1 - Fenstergröße beim Öffnen unverändert halten (Priority: P1) 🎯 MVP

**Goal**: Beim Öffnen einer DHD-Datei bleibt die Fenstergröße exakt unverändert und der Platzhalter bleibt innerhalb des sichtbaren Bereichs.

**Independent Test**: Anfangsgröße erfassen, große und kleine Datei öffnen und Fenstergröße sowie Platzhaltergeometrie vergleichen.

### Tests for User Story 1

- [X] T008 [US1] Add a failing GUI test for unchanged window size after successful open in `tests/test_main_window.py`.
- [X] T009 [US1] Add GUI tests for very large and very small DHD files staying inside `DiskView` in `tests/test_main_window.py`.
- [X] T010 [US1] Run `QT_QPA_PLATFORM=offscreen pytest -q tests/test_main_window.py tests/test_disk_view.py` and confirm US1 tests fail before the fix.

### Implementation for User Story 1

- [X] T011 [US1] Remove any automatic MainWindow `resize`, `adjustSize`, or size propagation behavior from open handling in `src/cmd_partitionscout/main_window.py`.
- [X] T012 [US1] Rebuild `DiskView` with existing window geometry only and no window-size influence in `src/cmd_partitionscout/disk_view.py`.
- [X] T013 [US1] Cap every placeholder width to `DiskView.available_width` after open in `src/cmd_partitionscout/disk_view.py`.
- [X] T014 [US1] Run `QT_QPA_PLATFORM=offscreen pytest -q tests/test_main_window.py tests/test_disk_view.py` and verify US1 tests pass.

**Checkpoint**: Opening does not change window size and visible disk geometry stays bounded.

## Phase 4: User Story 2 - Fenstergröße beim Schließen unverändert halten (Priority: P1)

**Goal**: Beim Schließen bleibt das Hauptfenster unverändert und der Datenträger wird vollständig entfernt.

**Independent Test**: Fenstergröße erfassen, Datei öffnen, Datei schließen und Größe sowie Darstellung vergleichen.

### Tests for User Story 2

- [X] T015 [US2] Add a failing GUI test for unchanged window size after close in `tests/test_main_window.py`.
- [X] T016 [US2] Add a regression test that close removes all disk widgets and recreates no fixed layout hints in `tests/test_main_window.py`.
- [X] T017 [US2] Run `QT_QPA_PLATFORM=offscreen pytest -q tests/test_main_window.py tests/test_disk_view.py` and confirm US2 tests before implementation.

### Implementation for User Story 2

- [X] T018 [US2] Make `DiskView.clear()` remove rows without affecting MainWindow geometry in `src/cmd_partitionscout/disk_view.py`.
- [X] T019 [US2] Ensure close handling calls no automatic MainWindow sizing function in `src/cmd_partitionscout/main_window.py`.
- [X] T020 [US2] Run `QT_QPA_PLATFORM=offscreen pytest -q tests/test_main_window.py tests/test_disk_view.py` and verify US2 tests pass.

**Checkpoint**: Closing leaves window size and layout stable.

## Phase 5: User Story 3 - Mehrfaches Öffnen und Schließen stabil halten (Priority: P1)

**Goal**: Zehn wiederholte Öffnen-/Schließen-Zyklen erzeugen weder Größenwachstum noch kumulative Widget-Hints.

**Independent Test**: Ausgangsgröße erfassen und zehn Zyklen mit derselben DHD-Datei ausführen.

### Tests for User Story 3

- [X] T021 [US3] Add a GUI regression test for ten open/close cycles with exact window size comparison in `tests/test_main_window.py`.
- [X] T022 [US3] Add a widget-count test ensuring rebuilds do not accumulate disk rows or layout items in `tests/test_disk_view.py`.
- [X] T023 [US3] Run `QT_QPA_PLATFORM=offscreen pytest -q tests/test_main_window.py tests/test_disk_view.py` and confirm US3 tests fail before implementation.

### Implementation for User Story 3

- [X] T024 [US3] Rework `_rebuild()` to remove every existing layout item and reuse no stale fixed-size widgets in `src/cmd_partitionscout/disk_view.py`.
- [X] T025 [US3] Keep `DiskView` width/height policies independent from its child placeholder hints in `src/cmd_partitionscout/disk_view.py`.
- [X] T026 [US3] Run `QT_QPA_PLATFORM=offscreen pytest -q tests/test_main_window.py tests/test_disk_view.py` and verify US3 tests pass.

**Checkpoint**: Repeated cycles are size-stable and no widgets accumulate.

## Phase 6: User Story 4 - Fenstergrößenänderung korrekt folgen (Priority: P2)

**Goal**: Manuelle Vergrößerung und Verkleinerung berechnen Platzhaltergeometrien neu, ohne die Fenstergröße selbst zu verändern.

**Independent Test**: Fenster auf zwei Breiten setzen und Platzhaltergeometrie sowie proportionale Verhältnisse prüfen.

### Tests for User Story 4

- [X] T027 [US4] Add resize tests for width increase/decrease and bounded placeholder width in `tests/test_disk_view.py`.
- [X] T028 [US4] Add a proportionality regression test for largest 100 percent and smaller disks relative to the maximum in `tests/test_disk_view.py`.
- [X] T029 [US4] Run `QT_QPA_PLATFORM=offscreen pytest -q tests/test_disk_view.py tests/test_main_window.py` and verify US4 behavior.

### Implementation for User Story 4

- [X] T030 [US4] Bound `resizeEvent` recalculation to available geometry and prevent window resize calls in `src/cmd_partitionscout/disk_view.py`.
- [X] T031 [US4] Keep the existing proportional calculation while clamping all placeholder widths to available width in `src/cmd_partitionscout/disk_layout.py`.
- [X] T032 [US4] Run `QT_QPA_PLATFORM=offscreen pytest -q tests/test_main_window.py tests/test_disk_view.py` and verify US4 tests pass.

**Checkpoint**: Resize is stable and proportional without layout overflow.

## Phase 7: Polish & Final Validation

**Purpose**: Full regression, UI review and acceptance validation.

- [X] T033 Run the complete offscreen test suite with `QT_QPA_PLATFORM=offscreen pytest -q` from the repository root.
- [X] T034 [P] Review `src/cmd_partitionscout/disk_view.py` for remaining fixed-width hints, `adjustSize`, `resize`, or repeated layout insertions.
- [X] T035 [P] Review `specs/005-datentraegerfenster-fix/quickstart.md` and update only validation instructions that differ from implementation.
- [X] T036 Verify every acceptance criterion and mark all tasks complete in `specs/005-datentraegerfenster-fix/tasks.md`.
- [X] T037 Restore and verify a visible bounded disk placeholder in `src/cmd_partitionscout/disk_view.py` and `tests/test_main_window.py`.

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1**: No dependencies; T001-T002 start immediately.
- **Phase 2**: Depends on T001-T002 and blocks US1-US4 implementation.
- **Phase 3**: Depends on T003-T007 and is the MVP window-size-open fix.
- **Phase 4**: Depends on US1 layout fix and T018-T019 close handling.
- **Phase 5**: Depends on US1/US2 and widget rebuild corrections.
- **Phase 6**: Depends on bounded layout implementation and US1-US3.
- **Phase 7**: Depends on T032 and all user-story phases.

### User Story Dependencies

- **US1**: No dependency on US2-US4 after foundation.
- **US2**: Depends on US1 bounded disk row/view behavior.
- **US3**: Depends on US1/US2 stable open/close and rebuild behavior.
- **US4**: Depends on bounded layout implementation, but resize logic remains independently testable.

### Parallel Opportunities

- T033 and T034 cannot run together as T033 is full test execution and T034 source review, but T034 and T035 may run in parallel after implementation.
- T034 and T035 have no shared files and may run in parallel.
- T003 and T005 modify separate test files? T003 and T005 both affect `tests/test_disk_view.py`, so they are not parallel.
- T006 and T004 modify separate source files and may be parallel after test T003/T005 define expected behavior.
- T008 and T009 modify the same `tests/test_main_window.py` and must remain sequential.
- T015 and T016 modify the same test file and must remain sequential.
- T021 and T022 modify separate test files and may run in parallel.

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete T001-T007 root-cause and foundational fix.
2. Complete T008-T010 open regressions.
3. Complete T011-T013 open correction.
4. Run T014 and stop for independent US1 validation.

### Incremental Delivery

1. Stabilize opening.
2. Stabilize closing.
3. Stabilize ten repeated cycles.
4. Stabilize resize and run final full regression.

## Phase 8: Convergence

- [X] T038 Replace `setFixedWidth` on `DiskPlaceholderWidget` in `src/cmd_partitionscout/disk_view.py` with bounded geometry that sets no minimum-width hint, so that shrinking the main window is no longer blocked (measured: after opening a disk at 1000 px, `resize(600)` leaves the window at 888 px and `resize(800)` at 1088 px) per US4/AC2, FR-010, contract: widget (contradicts)
- [X] T039 Add GUI regression tests in `tests/test_main_window.py` for shrinking the window with an open disk (window width follows the request, placeholder stays inside `DiskView`), for very large and very small DHD files, and for a `DiskView` minimum size hint independent of placeholder width per US4/AC2, US1/AC2-3, T005, T009, T027 (partial)
