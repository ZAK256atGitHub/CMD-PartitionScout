---
description: "Ausführbare Aufgaben für das Anwendungsmenü"
---

# Tasks: Anwendungsmenü

**Input**: Design documents from `specs/002-anwendung-menu/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/application-menu.md`, `quickstart.md`

**Tests**: Die Spezifikation verlangt sichtbare, anklickbare Menüpunkte sowie Regressiontests für das bestehende Hauptfenster.

**Organization**: Die Tasks sind nach User Story gruppiert, damit jede Story unabhängig implementiert und geprüft werden kann.

## Format: `[ID] [P?] [Story] Description`

- `[P]`: Kann parallel ausgeführt werden, wenn keine gemeinsame Datei geändert wird und keine unvollständige Abhängigkeit besteht.
- `[US1]`: Menü sichtbar machen und Einträge bereitstellen.
- `[US2]`: Bestehendes Hauptfensterverhalten unverändert halten.

## Phase 1: Setup

**Purpose**: Bestehenden Projektzustand als Ausgangspunkt bestätigen.

- [X] T001 Run the existing `tests/test_main_window.py` suite in the project environment and record the baseline behavior in `tests/test_main_window.py`.

## Phase 2: Foundational

**Purpose**: Gemeinsame Voraussetzungen für beide User Stories.

- [X] T002 Confirm that `src/cmd_partitionscout/main_window.py` is the single UI owner and that no persistent menu state or data model is required by `specs/002-anwendung-menu/data-model.md`.

**Checkpoint**: Existing project state and implementation boundary are confirmed.

## Phase 3: User Story 1 - Datei-Menü finden und öffnen (Priority: P1) 🎯 MVP

**Goal**: Eine native Qt-Menüleiste mit dem sichtbaren Menüpunkt `Datei` und den Einträgen `Öffnen`, `Schließen` und `Beenden` bereitstellen.

**Independent Test**: `MainWindow` instanziieren, Menüleiste und `Datei` prüfen, das Menü öffnen und alle drei Einträge sowie das Auslösen ohne Seiteneffekt prüfen.

### Tests for User Story 1

- [X] T003 [US1] Add failing Qt tests for the menu bar, top-level `Datei` menu, exactly three entries, and non-triggered window state in `tests/test_main_window.py` according to `specs/002-anwendung-menu/contracts/application-menu.md`.
- [X] T004 [US1] Run `QT_QPA_PLATFORM=offscreen pytest -q tests/test_main_window.py` and confirm the new US1 menu tests fail before implementation.

### Implementation for User Story 1

- [X] T005 [US1] Initialize a native Qt menu bar and the `Datei` menu in `src/cmd_partitionscout/main_window.py`.
- [X] T006 [US1] Add actions for `Öffnen`, `Schließen`, and `Beenden` to the `Datei` menu without signal connections in `src/cmd_partitionscout/main_window.py`.
- [X] T007 [US1] Run `QT_QPA_PLATFORM=offscreen pytest -q tests/test_main_window.py` and verify that the menu structure tests pass.

**Checkpoint**: User Story 1 provides a visible, selectable menu with three inactive entries.

## Phase 4: User Story 2 - Bestehende Fensterfunktionalität behalten (Priority: P2)

**Goal**: Sicherstellen, dass Menüänderungen Titel, Größe, Skalierbarkeit und Schließen-Verhalten des bestehenden Hauptfensters nicht beeinflussen.

**Independent Test**: Existing title, size, resize and close tests run together with menu-trigger tests; every window remains visible and unchanged after triggering a menu action.

### Tests for User Story 2

- [X] T008 [US2] Add a menu-trigger regression test that verifies title, size, visibility, central widget state, and window count remain unchanged in `tests/test_main_window.py`.
- [X] T009 [US2] Run `QT_QPA_PLATFORM=offscreen pytest -q tests/test_main_window.py` and confirm all existing window and new menu regressions pass.

### UI Validation for User Story 2

- [X] T010 [P] [US2] Perform the manual desktop validation from `specs/002-anwendung-menu/quickstart.md`: native appearance, menu visibility, entry selection, no side effects, and unchanged window behavior.

**Checkpoint**: User Stories 1 and 2 are complete and independently testable.

## Phase 5: Polish & Cross-Cutting Concerns

**Purpose**: Final cross-story validation and documentation consistency.

- [X] T011 Run the complete offscreen test suite with `QT_QPA_PLATFORM=offscreen pytest -q` from the repository root.
- [X] T012 [P] Review `specs/002-anwendung-menu/quickstart.md` against the final implementation and correct validation instructions only if behavior differs.

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; T001 starts immediately.
- **Foundational (Phase 2)**: Depends on T001; T002 blocks implementation in all user stories.
- **User Stories (Phase 3+)**: Depend on T002. US1 has priority P1 and should be completed before polishing US2; US2 additionally validates the code produced by US1.
- **Polish (Phase 5)**: Depends on T009 and T010 completion.

### User Story Dependencies

- **User Story 1 (P1)**: No dependency on US2. T003 precedes T004, T005-T006 precede T007.
- **User Story 2 (P2)**: Depends on the menu implementation from T005-T006. T008 precedes T009; T010 can run after T006 independently of T008/T009.

### Within Each User Story

- US1 tests in T003-T004 must be written and observed failing before implementation in T005-T006.
- T005 and T006 must remain sequential because both change `src/cmd_partitionscout/main_window.py`.
- US2 regression test T008 precedes T009 to keep test-first validation clear.
- Manual UI validation T010 has no shared file write and may occur while T008-T009 are being prepared.

## Parallel Opportunities

- T010 and T011 may run in parallel only after the implementation is complete because T010 performs manual UI validation and T011 runs the suite without changing a source file.
- T012 may run in parallel with T010 after implementation because it only updates documentation and does not modify source or test files.
- T005 and T006 are not parallel because they modify the same file.
- T003 and T008 are not parallel because they modify the same test file.
- No different user stories are marked `[P]` because US2 validates and protects behavior introduced by US1.

## Parallel Example: User Story 1

```text
No parallel implementation pair: T005 and T006 both modify src/cmd_partitionscout/main_window.py.
Tests T003 and T004 must remain sequential: T003 adds the test, T004 demonstrates failure.
```

## Parallel Example: User Story 2

```text
After T006: T010 manual UI validation can run independently of T008/T009.
T011 and T012 can run in parallel after T009 and T010.
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete T001-T002.
2. Complete T003-T004 and confirm the new tests fail.
3. Complete T005-T006.
4. Run T007 and stop for US1 validation.

### Incremental Delivery

1. Deliver and validate the menu structure as MVP.
2. Add the US2 regression test and verify existing window behavior remains unchanged.
3. Complete manual native UI validation and final cross-suite validation.
