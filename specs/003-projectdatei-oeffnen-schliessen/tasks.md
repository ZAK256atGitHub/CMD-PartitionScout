---
description: "Ausführbare Aufgaben für das Öffnen und Schließen von DHD-Dateien"
---

# Tasks: Projektdatei öffnen und schließen

**Input**: Design documents from `specs/003-projectdatei-oeffnen-schliessen/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/project-file-ui.md`, `contracts/file-lock.md`, `quickstart.md`

**Tests**: Unit-Tests für Dateizustand und Sperre sowie GUI-/Qt-Tests für Dateiauswahl und Titelleiste.

**Organization**: Tasks sind nach User Story gruppiert und in Abhängigkeiten ausgerichtet.

## Format: `[ID] [P?] [Story] Description`

- `[P]`: Parallel ausführbar; unterschiedliche Dateien, keine gemeinsame Abhängigkeit.
- `[US1]`: Projektdatei öffnen.
- `[US2]`: Projektdatei schließen.
- `[US3]`: Ausschließlich eine Projektdatei gleichzeitig verwalten.

## Phase 1: Setup

**Purpose**: Projektzustand und bestehende Implementierung bestätigen.

- [X] T001 Run the existing test suite and document the baseline in `tests/test_main_window.py`.
- [X] T002 Review the menu actions and window title implementation in `src/cmd_partitionscout/main_window.py`.

## Phase 2: Foundational

**Purpose**: Gemeinsame Dateiverwaltungs- und Sperrschnittstellen bereitstellen.

- [X] T003 Create the lock backend protocol and platform-neutral result types in `src/cmd_partitionscout/file_lock.py`.
- [X] T004 Create the Linux lock implementation for a live file descriptor in `src/cmd_partitionscout/file_lock.py`.
- [X] T005 [P] Create unit-test fixtures for temporary `.dhd` files and lock conflicts in `tests/test_project_file.py`.
- [X] T006 Create `ProjectFileManager` with runtime `Projektdatei.path`, `Projektdatei.extension`, `Projektdatei.is_open`, `Projektdatei.lock`, `Offener Projektzustand.current_file`, and `Offener Projektzustand.current_lock` constraints from `specs/003-projectdatei-oeffnen-schliessen/data-model.md` in `src/cmd_partitionscout/project_file.py`.

**Checkpoint**: Lock interface and single-project state are ready for user-story integration.

## Phase 3: User Story 1 - Projektdatei öffnen (Priority: P1) 🎯 MVP

**Goal**: Eine `.dhd`-Datei auswählen, sperren und mit vollständigem Pfad in der Titelleiste anzeigen.

**Independent Test**: Eine temporäre `.dhd`-Datei auswählen und prüfen, dass Sperre aktiv ist und die Titelleiste den vollständigen Pfad enthält.

### Tests for User Story 1

- [X] T007 [US1] Add failing unit tests for successful open, cancellation, already locked, missing file, and open failure in `tests/test_project_file.py`.
- [X] T008 [US1] Add GUI tests for the `.dhd` file filter and title update from `specs/003-projectdatei-oeffnen-schliessen/contracts/project-file-ui.md` in `tests/test_main_window.py`.
- [X] T009 [US1] Run `QT_QPA_PLATFORM=offscreen pytest -q tests/test_project_file.py tests/test_main_window.py` and confirm US1 tests fail before implementation.

### Implementation for User Story 1

- [X] T010 [US1] Connect `Datei > Öffnen` to the native Qt file dialog with only `DHD-Projektdateien (*.dhd)` in `src/cmd_partitionscout/main_window.py`.
- [X] T011 [US1] Implement successful `.dhd` acquisition and full-path title update in `src/cmd_partitionscout/project_file.py` and `src/cmd_partitionscout/main_window.py`.
- [X] T012 [US1] Implement cancellation, already locked, missing file, and open-failure handling without title or state changes in `src/cmd_partitionscout/project_file.py`.
- [X] T013 [US1] Run `QT_QPA_PLATFORM=offscreen pytest -q tests/test_project_file.py tests/test_main_window.py` and verify US1 tests pass.

**Checkpoint**: A DHD file can be selected and locked and is shown in the title without content access.

## Phase 4: User Story 2 - Geöffnetes Projekt schließen (Priority: P1)

**Goal**: Die aktuell gesperrte Datei schließen, die Sperre freigeben und die Titelleiste zurücksetzen.

**Independent Test**: Eine Datei öffnen, über `Datei > Schließen` schließen und prüfen, dass Sperre frei und Titel auf `CMD PartitionScout` zurückgesetzt ist.

### Tests for User Story 2

- [X] T014 [US2] Add unit tests for close with active file and close without active file in `tests/test_project_file.py`.
- [X] T015 [US2] Add GUI regression tests for title reset and no close error without an open file in `tests/test_main_window.py`.
- [X] T016 [US2] Run `QT_QPA_PLATFORM=offscreen pytest -q tests/test_project_file.py tests/test_main_window.py` and confirm close behavior before implementation.

### Implementation for User Story 2

- [X] T017 [US2] Connect `Datei > Schließen` to idempotent project closing in `src/cmd_partitionscout/main_window.py`.
- [X] T018 [US2] Implement lock release and reset to `current_file=None` and `current_lock=None` in `src/cmd_partitionscout/project_file.py`.
- [X] T019 [US2] Reset the title to `CMD PartitionScout` after successful close in `src/cmd_partitionscout/main_window.py`.
- [X] T020 [US2] Run `QT_QPA_PLATFORM=offscreen pytest -q tests/test_project_file.py tests/test_main_window.py` and verify US2 tests pass.

**Checkpoint**: Closing releases the lock and restores the title without changing the window lifecycle.

## Phase 5: User Story 3 - Ausschließlich eine Projektdatei offen (Priority: P2)

**Goal**: Sicherstellen, dass maximal eine Projektdatei gesperrt und aktiv ist.

**Independent Test**: Eine erste Datei öffnen, eine zweite erfolgreich auswählen und prüfen, dass die erste Sperre frei und nur die zweite Sperre aktiv ist.

### Tests for User Story 3

- [X] T021 [US3] Add unit tests for replacing file A with file B and for keeping file A unchanged after cancel or failed new acquisition in `tests/test_project_file.py`.
- [X] T022 [US3] Add GUI tests for title replacement and no duplicate open state in `tests/test_main_window.py`.
- [X] T023 [US3] Run `QT_QPA_PLATFORM=offscreen pytest -q tests/test_project_file.py tests/test_main_window.py` and verify US3 behavior.

### Implementation for User Story 3

- [X] T024 [US3] Implement acquire-before-release replacement logic so the previous lock is released only after the new lock succeeds in `src/cmd_partitionscout/project_file.py`.
- [X] T025 [US3] Keep the title unchanged on failed replacement and update it only for successful replacement in `src/cmd_partitionscout/main_window.py`.
- [X] T026 [US3] Run `QT_QPA_PLATFORM=offscreen pytest -q tests/test_project_file.py tests/test_main_window.py` and verify the single-open invariant.

**Checkpoint**: No scenario leaves two project files active or changes state after a failed selection.

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Abschluss, bestehende Regressionsprüfungen und Akzeptanzvalidierung.

- [X] T027 [P] Document the final Linux lock behavior and the Windows extension point in `specs/003-projectdatei-oeffnen-schliessen/research.md`.
- [X] T028 Run the complete offscreen test suite with `QT_QPA_PLATFORM=offscreen pytest -q` from the repository root.
- [X] T029 Perform the acceptance validation from `specs/003-projectdatei-oeffnen-schliessen/quickstart.md`, including automated GUI filter, lock, title, close, replacement, and error cases.
- [X] T030 Verify every acceptance criterion and mark the feature tasks complete in `specs/003-projectdatei-oeffnen-schliessen/tasks.md`.

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1**: No dependencies; T001-T002 can start immediately.
- **Phase 2**: Depends on Phase 1. T003-T006 block every user story.
- **Phase 3**: Depends on T003-T006 and should be completed for MVP validation.
- **Phase 4**: Depends on T003-T006 and T011-T012; should follow US1 because it reuses active project state.
- **Phase 5**: Depends on US1 and US2 state behavior; T024-T025 require T011-T020.
- **Phase 6**: Depends on T026 and all implementation phases.

### User Story Dependencies

- **US1**: Independent from US2/US3 after foundation; opens and locks one file.
- **US2**: Depends on US1 active project state for a complete close integration test.
- **US3**: Depends on US1 acquisition and US2 release behavior.

### Parallel Opportunities

- T005 can run in parallel with T003/T004 because it only creates test fixtures in a separate file.
- T027 can run in parallel with T028 after implementation because it only updates documentation.
- T007 and T008 must remain sequential with T009; T007 and T008 modify separate test files and could be implemented in parallel, but T009 waits for both.
- T014 and T015 can be prepared in separate test files but should be coordinated before T016.
- T021 and T022 modify separate test files and may be prepared in parallel; T023 waits for both.
- T010 and T011 modify the shared UI and project state path and must stay sequential.
- T017, T018, and T019 must stay sequential because title, menu, and state are coupled through `MainWindow` and `ProjectFileManager`.

## Parallel Example: User Story 1

```text
T007 [US1] Unit tests in tests/test_project_file.py
T008 [US1] GUI tests in tests/test_main_window.py
T009 [US1] waits for T007 and T008 before running the suite
```

## Parallel Example: User Story 2

```text
T014 [US2] Unit close tests in tests/test_project_file.py
T015 [US2] GUI close tests in tests/test_main_window.py
T016 [US2] waits for T014 and T015
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete T001-T006 foundation.
2. Complete T007-T009 test-first validation.
3. Complete T010-T012 implementation.
4. Run T013 and stop for independent US1 validation.

### Incremental Delivery

1. Deliver opening and locking as MVP.
2. Add close and title reset.
3. Add single-file replacement behavior.
4. Complete manual GUI validation and all acceptance criteria.

## Phase 7: Convergence

- [X] T031 Add a GUI test in `tests/test_main_window.py` asserting that `Datei > Öffnen` calls `QFileDialog.getOpenFileName` with exactly the filter `DHD-Projektdateien (*.dhd)` per FR-002 (partial)
- [X] T032 Add a GUI test in `tests/test_main_window.py` that triggers `Datei > Schließen` without an open file and asserts no dialog and an unchanged title `CMD PartitionScout` per US2/AC4 (partial)
- [X] T033 Add GUI tests in `tests/test_main_window.py` for replacing file A with file B (title shows B) and for a failed replacement (title and lock of A unchanged) per US3/AC2 (partial)
- [X] T034 Align the Linux lock in `src/cmd_partitionscout/file_lock.py` (currently whole-file `fcntl.flock`) with the POSIX record locking chosen in research Decision 1, or record `flock` as the final decision in `specs/003-projectdatei-oeffnen-schliessen/research.md` per plan: lock decision (contradicts)
