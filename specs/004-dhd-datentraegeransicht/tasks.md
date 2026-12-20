---
description: "Ausführbare Tasks für die grafische DHD-Datenträgeransicht"
---

# Tasks: DHD-Datenträgeransicht

**Input**: Design documents from `specs/004-dhd-datentraegeransicht/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/disk-view.md`, `contracts/disk-layout.md`, `quickstart.md`

**Tests**: Unit-Tests für Größenformatierung und Proportionen; GUI-Tests für leere Darstellung, Datenträgerzeilen, Platzhalter und Resize-Verhalten.

**Organization**: Tasks sind nach User Story gruppiert und zeigen Abhängigkeiten, Dateiänderungen und Parallelisierbarkeit.

## Format: `[ID] [P?] [Story] Description`

- `[P]`: Parallel ausführbar, wenn unterschiedliche Dateien und keine unvollständige Abhängigkeit betroffen sind.
- `[US1]`: Datenträgerdarstellung für eine geöffnete DHD-Datei.
- `[US2]`: Proportionale Größe und Fenster-Resize.
- `[US3]`: Erweiterbare Mehrfachdarstellung.

## Phase 1: Setup

**Purpose**: Bestehende Hauptfenster-, Projektdatei- und Teststruktur bestätigen.

- [X] T001 Run the existing test suite and record the baseline in `tests/test_main_window.py`.
- [X] T002 Review `src/cmd_partitionscout/main_window.py` and `src/cmd_partitionscout/project_file.py` for open, close, and title update integration points.

## Phase 2: Foundational

**Purpose**: Gemeinsame Daten-, Layout- und UI-Grundlagen bereitstellen.

- [X] T003 Create `VirtualDisk`, `DiskPlaceholder`, and `DiskList` runtime structures using `specs/004-dhd-datentraegeransicht/data-model.md` constraints in `src/cmd_partitionscout/disk_model.py`.
- [X] T004 Create byte size formatting and proportional layout calculation for `DiskPlaceholder.relative_width` and `DiskPlaceholder.pixel_width` in `src/cmd_partitionscout/disk_layout.py`.
- [X] T005 [P] Create unit-test fixtures for small, large, equal, zero, and multi-disk sizes in `tests/test_disk_view.py`.
- [X] T006 Create an empty Qt `DiskView` container that can contain a vertical ordered list of disk rows in `src/cmd_partitionscout/disk_view.py`.

**Checkpoint**: Data model, pure layout calculation, and empty Qt container are ready.

## Phase 3: User Story 1 - Geöffnete DHD-Datei als Datenträger sehen (Priority: P1) 🎯 MVP

**Goal**: Eine erfolgreiche DHD-Dateiöffnung als sichtbare Datenträgerzeile mit Nummer, Größe und Platzhalter darstellen.

**Independent Test**: Eine temporäre DHD-Datei öffnen und prüfen, dass genau eine Zeile „Datenträger 0“, die tatsächliche Dateigröße und genau ein Platzhalterblock enthält.

### Tests for User Story 1

- [X] T007 [US1] Add failing unit tests for actual file size and user-friendly Byte/KB/MB/GB/TB formatting in `tests/test_disk_view.py`.
- [X] T008 [US1] Add GUI tests for an empty view, one disk row, `Datenträger 0`, size text, and exactly one placeholder in `tests/test_main_window.py`.
- [X] T009 [US1] Run `QT_QPA_PLATFORM=offscreen pytest -q tests/test_disk_view.py tests/test_main_window.py` and confirm US1 tests fail before implementation.

### Implementation for User Story 1

- [X] T010 [US1] Implement `DiskRowWidget` with a left information area and a right placeholder area in `src/cmd_partitionscout/disk_view.py`.
- [X] T011 [US1] Implement `DiskPlaceholderWidget` as a neutral visual block without partition, volume, filesystem, or status text in `src/cmd_partitionscout/disk_view.py`.
- [X] T012 [US1] Integrate successful open and close state with `DiskView` in `src/cmd_partitionscout/main_window.py`.
- [X] T013 [US1] Add current DHD file size and `Datenträger 0` text to the row in `src/cmd_partitionscout/disk_view.py`.
- [X] T014 [US1] Run `QT_QPA_PLATFORM=offscreen pytest -q tests/test_disk_view.py tests/test_main_window.py` and verify US1 tests pass.

**Checkpoint**: Opening shows one disk row and closing removes the row completely.

## Phase 4: User Story 2 - Proportionale Datenträgerbreite (Priority: P1)

**Goal**: Platzhalterbreiten relativ zur größten Dateigröße berechnen und bei Fenstergrößenänderungen aktualisieren.

**Independent Test**: Zwei Größen wie 1 GB und 2 GB und mindestens zwei Fensterbreiten prüfen; der größte Platzhalter erhält 100 Prozent und der kleinere 50 Prozent.

### Tests for User Story 2

- [X] T015 [US2] Add unit tests for 1 GB vs 2 GB, identical sizes, zero size, very small size, and very large size in `tests/test_disk_view.py`.
- [X] T016 [US2] Add GUI resize tests that verify relative widths remain unchanged across at least two window widths in `tests/test_main_window.py`.
- [X] T017 [US2] Run `QT_QPA_PLATFORM=offscreen pytest -q tests/test_disk_view.py tests/test_main_window.py` and confirm US2 tests fail before implementation.

### Implementation for User Story 2

- [X] T018 [US2] Implement maximum-size normalization and `relative_width` calculation in `src/cmd_partitionscout/disk_layout.py`.
- [X] T019 [US2] Implement available-width to pixel-width conversion with a minimum visible width for very small disks in `src/cmd_partitionscout/disk_layout.py`.
- [X] T020 [US2] Apply calculated widths to placeholders and recalculate in `resizeEvent` or an equivalent resize hook in `src/cmd_partitionscout/disk_view.py`.
- [X] T021 [US2] Recalculate disk widths after open, close, and current disk replacement in `src/cmd_partitionscout/main_window.py`.
- [X] T022 [US2] Run `QT_QPA_PLATFORM=offscreen pytest -q tests/test_disk_view.py tests/test_main_window.py` and verify US2 tests pass.

**Checkpoint**: Placeholder widths scale proportionally and remain responsive to resize events.

## Phase 5: User Story 3 - Erweiterbare Mehrfachdarstellung (Priority: P2)

**Goal**: Eine Datenträgerliste bereitstellen, die zukünftige mehrere Zeilen und spätere Partitionselemente aufnehmen kann.

**Independent Test**: Mehrere modellierte Datenträger in der Liste hinzufügen, entfernen und in UI-Reihenfolge prüfen; in der aktuellen Ausgabe wird weiter höchstens die aktuell geöffnete DHD-Datei dargestellt.

### Tests for User Story 3

- [X] T023 [US3] Add model tests for ordered multiple disks, identical sizes, renumbering, and removal in `tests/test_disk_view.py`.
- [X] T024 [US3] Add GUI tests for vertical multiple-row layout and proportional widths using model data in `tests/test_main_window.py`.
- [X] T025 [US3] Run `QT_QPA_PLATFORM=offscreen pytest -q tests/test_disk_view.py tests/test_main_window.py` and verify US3 model/view behavior.

### Implementation for User Story 3

- [X] T026 [US3] Complete the ordered `DiskList` add/remove/replace operations in `src/cmd_partitionscout/disk_model.py`.
- [X] T027 [US3] Render `DiskList` entries vertically and assign visible disk numbers by list position in `src/cmd_partitionscout/disk_view.py`.
- [X] T028 [US3] Prepare a partition-slot container per disk placeholder without rendering partition data in `src/cmd_partitionscout/disk_view.py`.
- [X] T029 [US3] Keep the active application view limited to the currently open DHD file while preserving model support for multiple disks in `src/cmd_partitionscout/main_window.py`.
- [X] T030 [US3] Run `QT_QPA_PLATFORM=offscreen pytest -q tests/test_disk_view.py tests/test_main_window.py` and verify US3 tests pass.

**Checkpoint**: Disk list and vertical view are ready for future multiple disks and partition slots.

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Vollständige Validierung, bestehende Regression und Referenzbildabgleich.

- [X] T031 [P] Review the neutral Windows-like layout against `specs/004-dhd-datentraegeransicht/contracts/disk-view.md` and remove any accidental partition or volume text.
- [X] T032 Run the complete offscreen test suite with `QT_QPA_PLATFORM=offscreen pytest -q` from the repository root.
- [X] T033 Perform desktop GUI validation for no file, one file, close, resize, very small file, very large file, equal sizes, and future multiple-row layout.
- [X] T034 Verify every acceptance criterion and mark all tasks complete in `specs/004-dhd-datentraegeransicht/tasks.md`.

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1**: No dependencies; T001-T002 start immediately.
- **Phase 2**: Depends on Phase 1 and blocks all user stories.
- **Phase 3**: Depends on T003-T006 and provides the MVP display.
- **Phase 4**: Depends on US1 row components and T018-T020 layout implementation.
- **Phase 5**: Depends on US1/US2 model and view behavior.
- **Phase 6**: Depends on T030 and all prior implementation.

### User Story Dependencies

- **US1**: Independent after foundation; adds a single visible disk row.
- **US2**: Depends on US1 row and placeholder widgets plus the pure layout module.
- **US3**: Depends on US1/US2 and adds ordered list and vertical layout support.

### Within Each User Story

- Tests are written and run before implementation for US1, US2, and US3.
- T010-T013 share `disk_view.py` and `main_window.py`; they remain sequential as file-dependent tasks.
- T018 and T019 modify the same layout file and remain sequential.
- T026-T029 share model or view integration and remain sequential to avoid conflicting widget structure.

## Parallel Opportunities

- T005 can run in parallel with T003/T004 because it creates test fixtures in a separate file.
- T007 and T008 modify separate test files and may run in parallel; T009 waits for both.
- T015 and T016 modify separate test files and may run in parallel; T017 waits for both.
- T023 and T024 modify separate test files and may run in parallel; T025 waits for both.
- T031 can run in parallel with T032 after implementation because it reviews documentation/contracts separately from test execution.
- T010-T014, T018-T022, and T026-T030 are not parallelized because they update shared source files or depend on earlier UI structure.

## Parallel Example: User Story 1

```text
T007 [US1] Unit/layout tests in tests/test_disk_view.py
T008 [US1] GUI tests in tests/test_main_window.py
T009 [US1] waits for T007 and T008
```

## Parallel Example: User Story 2

```text
T015 [US2] Unit proportionality tests in tests/test_disk_view.py
T016 [US2] GUI resize tests in tests/test_main_window.py
T017 [US2] waits for T015 and T016
```

## Parallel Example: User Story 3

```text
T023 [US3] Model tests in tests/test_disk_view.py
T024 [US3] Vertical GUI tests in tests/test_main_window.py
T025 [US3] waits for T023 and T024
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete T001-T006.
2. Complete T007-T009 test-first validation.
3. Complete T010-T013 implementation.
4. Run T014 and stop for independent US1 validation.

### Incremental Delivery

1. Deliver empty/single disk UI.
2. Add proportional layout and resize behavior.
3. Add list-based multiple-disk and partition-slot preparation.
4. Complete desktop validation and acceptance criteria.

## Phase 7: Convergence

- [X] T035 Add ordered `add` and `remove` operations to `DiskList` in `src/cmd_partitionscout/disk_model.py` (currently only `replace_all`/`clear`) and cover removal of exactly one disk with renumbering in `tests/test_disk_view.py` per US3/AC2 (partial)
- [X] T036 Add GUI assertions in `tests/test_main_window.py` that the opened disk row shows the label text `Datenträger 0`, the formatted size text, and exactly one placeholder widget per US1/AC3 (partial)
- [X] T037 Add an empty partition-slot container per disk placeholder in `src/cmd_partitionscout/disk_view.py` that renders no partition data, as prepared by T028 per plan: future partition display (missing)
