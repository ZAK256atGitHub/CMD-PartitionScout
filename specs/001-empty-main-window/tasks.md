---
description: "Actionable implementation tasks for the empty main window feature"
---

# Tasks: Leeres Hauptfenster

**Input**: Design documents from `specs/001-empty-main-window/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/main-window.md`, `quickstart.md`

**Tests**: Included because each user story defines an independent test and acceptance scenarios in `spec.md`.

**Organization**: Tasks are grouped by user story in priority order. Existing project setup and application structure satisfy setup and foundational needs, so those phases contain no additional tasks.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Use only for tasks that can safely run in parallel on separate files without waiting on incomplete tasks.
- **[Story]**: Maps a task to its user story (`US1`, `US2`, or `US3`).
- Every task names the file it changes or validates.

## Path Conventions

- Application source: `src/cmd_partitionscout/`
- Tests: `tests/`
- Feature documents: `specs/001-empty-main-window/`

## Phase 1: Setup

**Purpose**: Project initialization and shared infrastructure.

No additional setup tasks are needed. Python packaging, PySide6, pytest, and the application entry points already exist in `pyproject.toml` and `src/cmd_partitionscout/`.

---

## Phase 2: Foundational

**Purpose**: Blocking prerequisites for all user stories.

No additional foundational tasks are needed. The current `MainWindow`, `QApplication` startup path, and offscreen pytest setup provide the required foundation.

---

## Phase 3: User Story 1 - Hauptfenster öffnen (Priority: P1) - MVP

**Goal**: Start the application and display an empty main window titled “CMD PartitionScout” at 1000 x 700 pixels when screen space permits.

**Independent Test**: Instantiate and display the window with the offscreen Qt platform; verify the title, initial size, and absence of an application-provided central widget.

### Tests for User Story 1

- [X] T001 [US1] Update the main-window test to assert the title, empty central area, and 1000 x 700 initial size in `tests/test_main_window.py`; run it and confirm the current implementation fails the new expectations.

### Implementation for User Story 1

- [X] T002 [US1] Update `MainWindow` to retain the “CMD PartitionScout” title, use the requested initial size, and remove the welcome label and status bar in `src/cmd_partitionscout/main_window.py`.

**Checkpoint**: The application opens one empty, titled main window at the requested initial size when available screen space permits.

---

## Phase 4: User Story 3 - Anwendung schließen (Priority: P1)

**Goal**: Closing the only main window terminates the application.

**Independent Test**: Run the application event loop in an isolated process, schedule the visible main window to close, and verify that the process exits successfully.

### Tests for User Story 3

- [X] T003 [US3] Add an isolated close-to-exit regression test using the offscreen Qt platform and a controlled event-loop close in `tests/test_main_window.py`.

### Implementation for User Story 3

- [X] T004 [US3] Verify that the startup event loop exits when the last window closes and add explicit quit handling only if the regression test shows it is needed in `src/cmd_partitionscout/app.py`.

**Checkpoint**: Closing the only visible main window ends the application, including after the window has been resized.

---

## Phase 5: User Story 2 - Fenstergröße anpassen (Priority: P2)

**Goal**: Allow users to change both window dimensions without fixed-size constraints.

**Independent Test**: Resize the window programmatically to at least two distinct sizes and confirm that both width and height changes are accepted; verify native edge-drag resizing manually.

### Tests for User Story 2

- [X] T005 [US2] Add a resizing regression test for two distinct sizes and verify both dimensions change in `tests/test_main_window.py`.

### Implementation for User Story 2

- [X] T006 [US2] Verify that `MainWindow` has no fixed, minimum, or maximum size constraint and remove any constraint that prevents user resizing in `src/cmd_partitionscout/main_window.py`.

**Checkpoint**: The window accepts multiple sizes and remains usable after resizing.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Validate the complete feature and its documented manual check.

- [X] T007 Run the offscreen test suite and complete the desktop smoke test described in `specs/001-empty-main-window/quickstart.md`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No tasks; the existing project is initialized.
- **Foundational (Phase 2)**: No tasks; existing app and test infrastructure are sufficient.
- **User Stories (Phases 3-5)**: No shared implementation prerequisite; recommended delivery order is US1, US3, then US2 by priority.
- **Polish (Phase 6)**: Depends on all user-story tasks.

### User Story Dependencies

- **US1 (P1)**: Independent after the existing project setup; T001 precedes T002.
- **US3 (P1)**: Independent after the existing project setup; T003 precedes T004. The regression test may confirm that Qt's existing last-window behavior already satisfies the requirement.
- **US2 (P2)**: Independent after the existing project setup; T005 precedes T006. The current window has no explicit size constraints, so T006 may require no source change.

### Parallel Opportunities

- **US1**: No safe within-story parallel pair; write and run T001 before changing the window in T002.
- **US3**: No safe within-story parallel pair; add the regression test in T003 before changing startup behavior in T004.
- **US2**: No safe within-story parallel pair; add the regression test in T005 before reviewing or changing size constraints in T006.
- The stories are behaviorally independent, but all share `tests/test_main_window.py` and US1/US2 share `src/cmd_partitionscout/main_window.py`; serialize edits to those files.

---

## Parallel Example: User Story 1

```text
No safe parallel task pair. Complete T001 before T002.
```

## Parallel Example: User Story 3

```text
No safe parallel task pair. Complete T003 before T004.
```

## Parallel Example: User Story 2

```text
No safe parallel task pair. Complete T005 before T006.
```

---

## Implementation Strategy

### MVP First

1. Complete US1 (T001-T002) to deliver the empty titled window.
2. Complete US3 (T003-T004) before considering the MVP complete, since closing the application is a P1 acceptance criterion.
3. Validate both P1 stories independently.

### Incremental Delivery

1. Deliver US1 and verify the empty window, title, and initial size.
2. Deliver US3 and verify closing the last window exits the application.
3. Deliver US2 and verify window resizing, then complete the documented smoke test.

## Notes

- Test tasks are included because the feature specification explicitly provides independent tests and acceptance scenarios for every user story.
- Each task follows the required checkbox, sequential ID, optional parallel marker, story label, and file-path format.
- No entity fields or persistent data constraints exist; `data-model.md` describes only transient window lifecycle states.