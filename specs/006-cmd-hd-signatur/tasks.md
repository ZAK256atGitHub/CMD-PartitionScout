---
description: "Ausführbare Tasks zur Erkennung der CMD-HD-Signatur und Darstellung einer roten Positionslinie"
---

# Tasks: CMD-HD-Signatur in DHD-Dateien erkennen

**Input**: Design documents from `specs/006-cmd-hd-signatur/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/dhd-analysis.md`, `contracts/cmd-hd-marker.md`, `quickstart.md`

**Tests**: Unit-Tests für ROM-Suchsequenz und relative Position sowie Qt-GUI-Tests für rote Linie, Fehler und Resize.

**Organization**: Tasks sind nach User Story gruppiert. Dateianalyse, Datenmodell, Positionsberechnung und GUI-Darstellung sind separat.

## Format: `[ID] [P?] [Story] Description`

- `[P]`: Parallel ausführbar, wenn keine gemeinsame Datei geändert wird.
- `[US1]`: CMD-HD-Signatur exakt mit dem ROM-Verfahren finden.
- `[US2]`: Gefundene Position in der Datenträgeransicht markieren.
- `[US3]`: Fehler und beschädigte beziehungsweise zu kleine Dateien kontrolliert behandeln.

## Phase 1: Setup

**Purpose**: Bestehenden DHD-Analyse-, Datenträger- und Testzustand bestätigen.

- [X] T001 Run the existing test suite and record the baseline in `tests/test_main_window.py` and `tests/test_disk_view.py`.
- [X] T002 Review the DHD file-opening path and `DiskPlaceholderWidget` integration in `src/cmd_partitionscout/main_window.py` and `src/cmd_partitionscout/disk_view.py`.
- [X] T003 Review the DHD format candidate formula and exact 16-byte signature from [VICE-Handbuch, Abschnitt 17.12 „The DHD disk image format“](https://vice-emu.sourceforge.io/vice_17.html#SEC440) and `specs/006-cmd-hd-signatur/contracts/dhd-analysis.md`.

## Phase 2: Foundational

**Purpose**: Gemeinsame Analyse-, Daten- und Positionsgrundlagen bereitstellen.

- [X] T004 Create `CmdHdSearchResult` and `CmdHdMarker` runtime structures with `signature_offset_bytes`, `relative_position`, `pixel_x`, and `visible` fields in `src/cmd_partitionscout/disk_model.py` according to `specs/006-cmd-hd-signatur/data-model.md`.
- [X] T005 Create an exact 16-byte CMD-HD signature constant in `src/cmd_partitionscout/dhd_analysis.py`.
- [X] T006 Implement the ROM candidate sequence `X=0`, candidate `(X+2)*512+0xF0`, and `X+=128` in `src/cmd_partitionscout/dhd_analysis.py`.
- [X] T007 [P] Create temporary DHD test file fixtures for first candidate, later candidate, no signature, partial signature, and file-end in `tests/test_dhd_analysis.py`.
- [X] T008 Implement marker position calculation `relative_position = offset / file_size` and bounded pixel position in `src/cmd_partitionscout/disk_layout.py`.

**Checkpoint**: Exact ROM search and marker position functions exist independently of Qt rendering.

## Phase 3: User Story 1 - CMD-HD-Bereich erkennen (Priority: P1) 🎯 MVP

**Goal**: Eine DHD-Datei mit der dokumentierten ROM-Suchsequenz untersuchen und den exakten Signaturbyteoffset speichern.

**Independent Test**: Temporäre DHD-Dateien mit Signatur bei der ersten möglichen Position und späteren Kandidaten öffnen und den exakten Offset prüfen.

### Tests for User Story 1

- [X] T009 [US1] Add unit tests for the signature at `0x5F0` and exact return of `0x5F0` in `tests/test_dhd_analysis.py`.
- [X] T010 [US1] Add unit tests for a later candidate reached through repeated `X+=128` increments in `tests/test_dhd_analysis.py`.
- [X] T011 [US1] Add negative unit tests for missing signature, partial signature, too-small file, and end of file in `tests/test_dhd_analysis.py`.
- [X] T012 [US1] Run `QT_QPA_PLATFORM=offscreen pytest -q tests/test_dhd_analysis.py` and confirm US1 tests fail before implementation.

### Implementation for User Story 1

- [X] T013 [US1] Implement `find_cmd_hd_signature(path) -> CmdHdSearchResult` with no alternative linear search in `src/cmd_partitionscout/dhd_analysis.py`.
- [X] T014 [US1] Ensure candidate reads stop at the first complete exact 16-byte match and never inspect outside the file in `src/cmd_partitionscout/dhd_analysis.py`.
- [X] T015 [US1] Integrate successful analysis into the open-state path in `src/cmd_partitionscout/main_window.py` after existing file lock success.
- [X] T016 [US1] Run `QT_QPA_PLATFORM=offscreen pytest -q tests/test_dhd_analysis.py tests/test_project_file.py` and verify US1 tests pass.

**Checkpoint**: First and later CMD-HD candidates return exact offsets and negative cases remain stable.

## Phase 4: User Story 2 - Gefundene CMD-HD-Position grafisch markieren (Priority: P1)

**Goal**: Eine rote vertikale Linie proportional zur Dateigröße im rechten Platzhalterbereich anzeigen.

**Independent Test**: Eine Datei mit bekannter Dateigröße und Signaturposition öffnen und die Linienposition bei 25 und 50 Prozent prüfen.

### Tests for User Story 2

- [X] T017 [US2] Add unit tests for 25 percent, 50 percent, and out-of-range marker positions in `tests/test_dhd_analysis.py`.
- [X] T018 [US2] Add GUI tests for one red vertical line inside the placeholder and no marker for a missing signature in `tests/test_disk_view.py`.
- [X] T019 [US2] Add resize tests that recalculate the red line proportionally in `tests/test_disk_view.py`.
- [X] T020 [US2] Run `QT_QPA_PLATFORM=offscreen pytest -q tests/test_dhd_analysis.py tests/test_disk_view.py tests/test_main_window.py` and confirm US2 tests fail before implementation.

### Implementation for User Story 2

- [X] T021 [US2] Extend `VirtualDisk` or the current runtime disk object with optional `CmdHdSearchResult` and marker state in `src/cmd_partitionscout/disk_model.py`.
- [X] T022 [US2] Add a red vertical marker overlay inside `DiskPlaceholderWidget` in `src/cmd_partitionscout/disk_view.py`.
- [X] T023 [US2] Recalculate marker pixel position on placeholder resize without changing placeholder or window width in `src/cmd_partitionscout/disk_view.py`.
- [X] T024 [US2] Pass the analysis result and file size to the disk row during open and clear it during close in `src/cmd_partitionscout/main_window.py`.
- [X] T025 [US2] Run `QT_QPA_PLATFORM=offscreen pytest -q tests/test_dhd_analysis.py tests/test_disk_view.py tests/test_main_window.py` and verify US2 tests pass.

**Checkpoint**: Exact CMD-HD offset produces a red proportional marker; resize recalculates it.

## Phase 5: User Story 3 - Ungültige und beschädigte Dateien kontrolliert behandeln (Priority: P2)

**Goal**: Kein Treffer darf Anzeige, Bedienbarkeit oder bestehende Datenträgerdarstellung negativ beeinflussen.

**Independent Test**: Keine Signatur, zu kleine Datei und beschädigter Lesefehler öffnen und prüfen, dass keine Linie erscheint und die Datenträgerdarstellung erhalten bleibt.

### Tests for User Story 3

- [X] T026 [US3] Add unit and GUI tests for no-signature and read-error results in `tests/test_dhd_analysis.py` and `tests/test_disk_view.py`.
- [X] T027 [US3] Add a close/reset test that removes the marker and stored offset in `tests/test_main_window.py`.
- [X] T028 [US3] Run `QT_QPA_PLATFORM=offscreen pytest -q tests/test_dhd_analysis.py tests/test_disk_view.py tests/test_main_window.py` and verify US3 behavior.

### Implementation for User Story 3

- [X] T029 [US3] Return a no-match result and clear marker state for missing signature or read failure in `src/cmd_partitionscout/dhd_analysis.py`.
- [X] T030 [US3] Reset the CMD-HD result and hide the marker when the project file closes in `src/cmd_partitionscout/main_window.py` and `src/cmd_partitionscout/disk_view.py`.
- [X] T031 [US3] Run `QT_QPA_PLATFORM=offscreen pytest -q tests/test_dhd_analysis.py tests/test_disk_view.py tests/test_main_window.py` and verify US3 tests pass.

**Checkpoint**: Invalid files leave the existing disk row and application state usable.

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Regression, Dokumentation und abschließende Akzeptanzvalidierung.

- [X] T032 [P] Review [VICE-Handbuch, Abschnitt 17.12 „The DHD disk image format“](https://vice-emu.sourceforge.io/vice_17.html#SEC440) and align comments or constants only where the ROM formula is implemented in `src/cmd_partitionscout/dhd_analysis.py`.
- [X] T033 Run the complete offscreen test suite with `QT_QPA_PLATFORM=offscreen pytest -q` from the repository root.
- [X] T034 Verify existing window size, existing disk placeholder, open/close, and lock behavior remain unchanged in `tests/test_main_window.py` and `tests/test_project_file.py`.
- [X] T035 Verify every acceptance criterion and mark all tasks complete in `specs/006-cmd-hd-signatur/tasks.md`.

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1**: No dependencies; T001-T003 start immediately.
- **Phase 2**: Depends on Phase 1 and provides data/search/marker foundation.
- **Phase 3**: Depends on T004-T008 and delivers exact CMD-HD offset detection.
- **Phase 4**: Depends on US1 and marker data foundation.
- **Phase 5**: Depends on US1/US2 and provides controlled error behavior.
- **Phase 6**: Depends on T031 and all prior implementation.

### User Story Dependencies

- **US1**: Independent after foundational search implementation.
- **US2**: Depends on US1 offset result and existing placeholder width.
- **US3**: Depends on US1 and US2 state/reset behavior.

### Within Each User Story

- US1 tests precede `dhd_analysis.py` implementation.
- US2 tests precede marker overlay and model integration.
- US3 tests precede reset/error behavior.
- Foundation tasks T004-T006 modify separate concerns and may be tracked independently, but T006 is needed before US1 tests implementation.

## Parallel Opportunities

- T007 can run in parallel with T004-T006 because it only creates test fixtures in `tests/test_dhd_analysis.py`.
- T009, T010, and T011 are in the same test file and must remain sequential.
- T017 and T019 modify separate test concerns? T017/T019 share `tests/test_dhd_analysis.py` and `tests/test_disk_view.py` respectively, so T017 and T019 can run in parallel; T018 is in `tests/test_disk_view.py` and should be coordinated with T019.
- T026 and T027 modify separate test files and may run in parallel.
- T032 and T033 may run in parallel after implementation because documentation review and test execution do not share source files.
- T013-T015 modify source files and remain sequential; T021-T024 modify model/view/main-window source files and remain sequential.

## Parallel Example: User Story 1

```text
T009/T010/T011 tests in one test file; execute sequentially
T013 implementation in src/cmd_partitionscout/dhd_analysis.py
T015 integration in src/cmd_partitionscout/main_window.py after T013
```

## Parallel Example: User Story 2

```text
T017 [US2] Position tests in tests/test_dhd_analysis.py
T018 [US2] Marker GUI tests in tests/test_disk_view.py
T019 [US2] Resize GUI tests in tests/test_disk_view.py
T020 waits for T017-T019
```

## Parallel Example: User Story 3

```text
T026 [US3] Error tests in tests/test_dhd_analysis.py and tests/test_disk_view.py
T027 [US3] Close/reset test in tests/test_main_window.py
T028 waits for T026 and T027
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete T001-T008 foundation.
2. Complete T009-T012 test-first validation.
3. Complete T013-T015 exact analysis implementation.
4. Run T016 and stop for US1 validation.

### Incremental Delivery

1. Deliver exact ROM-signature detection.
2. Add red marker and resize position.
3. Add controlled error/reset behavior.
4. Complete full regression and acceptance validation.

## Phase 7: Convergence

- [X] T036 Correct the candidate formula in `specs/006-cmd-hd-signatur/contracts/dhd-analysis.md` from `(X + 2) * 512 + 0xF0` (yields `0x4F0` for `X=0`) to `X * 512 + 0x500 + 0xF0` (`0x5F0`), matching [VICE-Handbuch, Abschnitt 17.12 „The DHD disk image format“](https://vice-emu.sourceforge.io/vice_17.html#SEC440), `src/cmd_partitionscout/dhd_analysis.py` and T009 per FR-003, contract: analysis (contradicts)
- [X] T037 Add tests in `tests/test_main_window.py` / `tests/test_disk_view.py` for marker recalculation across two window widths (within 1 px of the relative position), no marker for an opened file without signature, and no marker plus visible disk row for an unreadable file per SC-005, US3/AC1, US3/AC3, T018, T019, T026 (partial)
- [X] T038 Hold the CMD-HD marker state (`relative_position`, `pixel_x`, `visible`) in a `CmdHdMarker` model object in `src/cmd_partitionscout/disk_model.py` instead of only in the widget per T004, data-model: CMD-HD-Markierung (partial)
