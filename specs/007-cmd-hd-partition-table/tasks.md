---
description: "Ausführbare Tasks zum Einlesen der CMD-HD-Partitionstabelle"
---

# Tasks: CMD-HD-Partitionstabelle einlesen

**Input**: Design documents from `specs/007-cmd-hd-partition-table/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/partition-table-analysis.md`, `contracts/partition-data.md`, `quickstart.md`

**Tests**: Unit-Tests für Tabellenposition, Verkettung, Einheiten, Partitionstypen, Namen, IDs und Fehler sowie Regressionsprüfungen für bestehende Funktionen.

**Organization**: Tasks sind nach den Partitionstabellen-User-Stories gruppiert und enthalten klare Abhängigkeiten.

## Format: `[ID] [P?] [Story] Description`

- `[P]`: Parallel ausführbar, wenn keine gemeinsame Datei geändert wird.
- `[US1]`: Position der Partitionstabelle bestimmen.
- `[US2]`: Verkettete Tabellen-Sektoren einlesen.
- `[US3]`: Partitionseinträge intern speichern.
- `[US4]`: Fehler stabil behandeln.

## Phase 1: Setup

**Purpose**: Bestehenden CMD-HD-, Datenträger- und Testzustand bestätigen.

- [X] T001 Run the existing test suite and record the baseline in `tests/test_dhd_analysis.py`, `tests/test_disk_view.py`, and `tests/test_main_window.py`.
- [X] T002 Review the existing CMD-HD search result and `VirtualDisk` state in `src/cmd_partitionscout/dhd_analysis.py` and `src/cmd_partitionscout/disk_model.py`.
- [X] T003 Review the documented `$E6-$E7`, 256-byte sector, 32-byte entry, MSB start, and MSB size fields in [VICE-Handbuch, Abschnitt 17.12 „The DHD disk image format“](https://vice-emu.sourceforge.io/vice_17.html#SEC440).

## Phase 2: Foundational

**Purpose**: Gemeinsame Einheiten-, Daten- und ID-Strukturen bereitstellen.

- [X] T004 Create `PartitionTableLocation`, `PartitionTableSector`, `PartitionEntry`, and `PartitionTableResult` runtime structures in `src/cmd_partitionscout/partition_model.py` according to `specs/007-cmd-hd-partition-table/data-model.md`.
- [X] T005 Create explicit unit helpers for SCSI 512-byte blocks and CMD 256-byte sectors in `src/cmd_partitionscout/partition_table.py`.
- [X] T006 Implement a runtime-only partition ID generator that is unique and independent of name, type, position, size, and list sorting in `src/cmd_partitionscout/partition_model.py`.
- [X] T007 [P] Create temporary binary DHD table fixtures for valid, chained, empty, damaged, looped, and end-of-file cases in `tests/test_partition_table.py`.
- [X] T008 Create PETASCII decoding and `$A0` padding removal helpers in `src/cmd_partitionscout/partition_table.py`.

**Checkpoint**: Unit model, stable IDs, PETASCII decoding, and binary fixture infrastructure are ready.

## Phase 3: User Story 1 - Position der Partitionstabelle bestimmen (Priority: P1) 🎯 MVP

**Goal**: Das `$E6-$E7`-Feld aus der gefundenen CMD-HD-Konfiguration lesen und den absoluten Tabellen-Sektoroffset bestimmen.

**Independent Test**: Eine Testdatei mit bekanntem `$E6-$E7`-Wert einlesen und Tabellenposition in CMD-Sektoren und Bytes prüfen.

### Tests for User Story 1

- [X] T009 [US1] Add unit tests for reading big-endian `$E6-$E7` as a CMD-sector offset in `tests/test_partition_table.py`.
- [X] T010 [US1] Add unit tests for converting the sector offset with `X*$200 + sector*256` and rejecting out-of-file positions in `tests/test_partition_table.py`.
- [X] T011 [US1] Run `QT_QPA_PLATFORM=offscreen pytest -q tests/test_partition_table.py` and confirm US1 tests fail before implementation.

### Implementation for User Story 1

- [X] T012 [US1] Implement configuration-block lookup using the existing absolute CMD-HD start position in `src/cmd_partitionscout/partition_table.py`.
- [X] T013 [US1] Decode `$E6-$E7` as MSB CMD sectors and store `PartitionTableLocation` in `src/cmd_partitionscout/partition_model.py`.
- [X] T014 [US1] Return no table location for invalid or unreadable configuration fields in `src/cmd_partitionscout/partition_table.py`.
- [X] T015 [US1] Run `QT_QPA_PLATFORM=offscreen pytest -q tests/test_partition_table.py` and verify US1 tests pass.

**Checkpoint**: The configured CMD-HD table position is determined exactly in CMD sectors and bytes.

## Phase 4: User Story 2 - Verkettete Partitionstabellen-Sektoren einlesen (Priority: P1)

**Goal**: Der Verkettung von 256-Byte-Tabellensektoren folgen und alle Tabellen-Sektoren in Reihenfolge sammeln.

**Independent Test**: Eine Zwei-Sektor-Kette mit gültigem Endmarker einlesen und vollständige Eintragsreihenfolge prüfen.

### Tests for User Story 2

- [X] T016 [US2] Add unit tests for exactly 256-byte sectors and eight 32-byte entry slots in `tests/test_partition_table.py`.
- [X] T017 [US2] Add unit tests for valid next-sector links and the `00 FF` end marker in `tests/test_partition_table.py`.
- [X] T018 [US2] Add unit tests for invalid links, loops, and unexpected end of file in `tests/test_partition_table.py`.
- [X] T019 [US2] Run `QT_QPA_PLATFORM=offscreen pytest -q tests/test_partition_table.py` and confirm US2 tests fail before implementation.

### Implementation for User Story 2

- [X] T020 [US2] Implement exact 256-byte table-sector reading and first-two-byte link parsing in `src/cmd_partitionscout/partition_table.py`.
- [X] T021 [US2] Implement the table-sector chain loop with visited-sector detection and normal `00 FF` termination in `src/cmd_partitionscout/partition_table.py`.
- [X] T022 [US2] Store the reconstructed ordered sector list without publishing a partial result on global chain failure in `src/cmd_partitionscout/partition_model.py`.
- [X] T023 [US2] Run `QT_QPA_PLATFORM=offscreen pytest -q tests/test_partition_table.py` and verify US2 tests pass.

**Checkpoint**: Complete table sectors are reconstructed or no successful partial table is published.

## Phase 5: User Story 3 - Partitionseinträge intern speichern (Priority: P1)

**Goal**: Gültige Partitionen mit Typ, PETASCII-Name, Start, Größe, Systemkennzeichnung, Reihenfolge, ID und Rohdaten speichern.

**Independent Test**: Mehrere gültige Einträge, darunter Partition 0, einlesen und jedes Datenfeld sowie die ID prüfen.

### Tests for User Story 3

- [X] T024 [US3] Add unit tests for all documented partition types from `0x00` through `0xFF` in `tests/test_partition_table.py`.
- [X] T025 [US3] Add unit tests for PETASCII names, `$A0` padding removal, identical names, and Unicode strings in `tests/test_partition_table.py`.
- [X] T026 [US3] Add unit tests for 24-bit MSB start blocks, 16-bit MSB size blocks, and 512-byte block values in `tests/test_partition_table.py`.
- [X] T027 [US3] Add unit tests for system partition 0, unique IDs, stable IDs, original order, and exact 32-byte raw data in `tests/test_partition_table.py`.
- [X] T028 [US3] Add a unit test that type `0x00` entries receive no partition ID and no valid partition object in `tests/test_partition_table.py`.
- [X] T029 [US3] Run `QT_QPA_PLATFORM=offscreen pytest -q tests/test_partition_table.py` and confirm US3 tests fail before implementation.

### Implementation for User Story 3

- [X] T030 [US3] Implement parsing of each 32-byte partition entry into type, PETASCII name, MSB start and MSB size in `src/cmd_partitionscout/partition_table.py`.
- [X] T031 [US3] Store exact 32 entry bytes in `PartitionEntry.raw_data` and preserve entry order in `PartitionEntry.order` in `src/cmd_partitionscout/partition_model.py`.
- [X] T032 [US3] Assign exactly one stable runtime `partition_id` to every valid entry except type `0x00` in `src/cmd_partitionscout/partition_model.py`.
- [X] T033 [US3] Mark Partition 0 as `is_system_partition=True` and keep no other entry marked as system partition in `src/cmd_partitionscout/partition_model.py`.
- [X] T034 [US3] Attach the ordered partition table result to the runtime disk state without changing existing UI fields in `src/cmd_partitionscout/disk_model.py`.
- [X] T035 [US3] Run `QT_QPA_PLATFORM=offscreen pytest -q tests/test_partition_table.py tests/test_dhd_analysis.py tests/test_main_window.py` and verify US3 tests pass.

**Checkpoint**: Valid partitions are internally complete, ordered, identified, and separable from raw table data.

## Phase 6: User Story 4 - Fehler stabil behandeln (Priority: P2)

**Goal**: Ungültige Tabelle, Verkettung, Startposition, Einträge und Dateiende dürfen die Anwendung oder bestehende CMD-HD-Daten nicht beschädigen.

**Independent Test**: Beschädigte Tabellen, ungültige Verkettung und Dateiende einlesen und prüfen, dass keine Teilpartitionenliste publiziert wird.

### Tests for User Story 4

- [X] T036 [US4] Add unit tests for invalid table location and invalid SCSI/CMD unit conversion in `tests/test_partition_table.py`.
- [X] T037 [US4] Add unit tests for invalid or incomplete entries and ensure no partition object or ID is created in `tests/test_partition_table.py`.
- [X] T038 [US4] Add GUI/regression tests that damaged table data leaves CMD-HD marker and disk view unchanged in `tests/test_main_window.py`.
- [X] T039 [US4] Run `QT_QPA_PLATFORM=offscreen pytest -q tests/test_partition_table.py tests/test_main_window.py` and confirm US4 behavior.

### Implementation for User Story 4

- [X] T040 [US4] Implement a partition table status/result contract that never publishes partial data on global table failure in `src/cmd_partitionscout/partition_model.py`.
- [X] T041 [US4] Safely stop on invalid links, loops, out-of-file sector positions, and unexpected end of file in `src/cmd_partitionscout/partition_table.py`.
- [X] T042 [US4] Discard invalid entries while retaining existing CMD-HD and disk state in `src/cmd_partitionscout/partition_table.py`.
- [X] T043 [US4] Run `QT_QPA_PLATFORM=offscreen pytest -q tests/test_partition_table.py tests/test_main_window.py` and verify US4 tests pass.

**Checkpoint**: Fehler führen zu kontrollierten Ergebnissen und beschädigen keine bestehende Darstellung oder CMD-HD-Daten.

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Regression, UI-Unverändertheit und abschließende Akzeptanzvalidierung.

- [X] T044 [P] Review [VICE-Handbuch, Abschnitt 17.12 „The DHD disk image format“](https://vice-emu.sourceforge.io/vice_17.html#SEC440) and align unit comments in `src/cmd_partitionscout/partition_table.py` without adding UI behavior.
- [X] T045 Run the complete offscreen test suite with `QT_QPA_PLATFORM=offscreen pytest -q` from the repository root.
- [X] T046 Verify DHD open/close, CMD-HD signature, CMD-HD marker, disk view, window size, and partition table state remain compatible in `tests/test_main_window.py` and `tests/test_project_file.py`.
- [X] T047 Verify every acceptance criterion and mark all tasks complete in `specs/007-cmd-hd-partition-table/tasks.md`.

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1**: No dependencies; T001-T003 start immediately.
- **Phase 2**: Depends on Phase 1 and blocks all user stories.
- **Phase 3**: Depends on T004-T008 and provides the MVP location logic.
- **Phase 4**: Depends on US1 and T020-T022 chain implementation.
- **Phase 5**: Depends on US2 and entry parsing foundation.
- **Phase 6**: Depends on US1-US5 and protects against partial or invalid results.
- **Phase 7**: Depends on T043 and all prior implementation.

### User Story Dependencies

- **US1**: Independent after foundation; determines table location.
- **US2**: Depends on US1 table location.
- **US3**: Depends on US2 reconstructed sectors.
- **US4**: Depends on US1-US3 and prevents partial/invalid storage.

### Within Each User Story

- US1 tests precede configuration implementation.
- US2 tests precede chain implementation.
- US3 tests precede entry and ID implementation.
- US4 tests precede global error handling.
- Entry validation must not alter source DHD data or UI state.

## Parallel Opportunities

- T005 and T007 affect separate source/test files and may run in parallel after T004.
- T009-T010 share `tests/test_partition_table.py` and must remain sequential.
- T016-T018 share `tests/test_partition_table.py` and must remain sequential.
- T024-T028 share `tests/test_partition_table.py` and must remain sequential.
- T036-T037 share `tests/test_partition_table.py` and must remain sequential.
- T044 documentation review and T045 full suite may run in parallel after implementation.
- T012-T014, T020-T022, T030-T034, and T040-T042 remain sequential due to shared source files or dependencies.

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete T001-T008 foundation.
2. Complete T009-T011 table-location tests.
3. Complete T012-T014 location implementation.
4. Run T015 and stop for US1 validation.

### Incremental Delivery

1. Deliver table location.
2. Deliver chained sector reconstruction.
3. Deliver partitions, names, units, IDs and raw data.
4. Deliver controlled failure handling and regression validation.

## Phase 8: Convergence

- [X] T048 Fix the sector-chain link resolution in `_read_next_sector_offset` in `src/cmd_partitionscout/partition_table.py`: the table is one track (track 1) of 32 zero-based sectors, so link `T/S` with `T=1` resolves to `table_byte_offset + S * 256`, and only `00 FF` ends the chain. Today `01 01` (the real link of sector 0, see `test_data/drive56.dhd`) is treated as end of chain and `S-1` is off by one, so every partition in sectors 1-31 (partition numbers 8-255) is silently dropped while the result reports `success` per FR-005, FR-008, US2/AC2 (contradicts)
- [X] T049 Rewrite the chain fixtures in `tests/test_partition_table.py` to use real `01 xx` track/sector links and add a test with a partition in table sector 1 and in sector 31 that must be read per US2/AC2, SC-002 (partial)
- [X] T050 Derive `partition_number` from the entry slot (`sector_index * 8 + slot`) instead of the count of valid entries in `src/cmd_partitionscout/partition_table.py`, since deleted entries leave the other entries in place (measured: with partition 1 deleted, the entry in slot 3 is reported as partition 1), and add a test per FR-011, FR-012, contract: partition_number (contradicts)
- [X] T051 Mark only the entry in slot 0 as system partition (type `0xFF` at partition number 0, starting at `X*$200`) and reject type `0xFF` in other slots in `src/cmd_partitionscout/partition_table.py` per FR-012, US3/AC2, T033 (partial)
- [X] T052 Discard entries whose end (`start + size` blocks) lies beyond the end of the file, not only entries whose start does, in `src/cmd_partitionscout/partition_table.py` per FR-013 (partial)
- [X] T053 Add the GUI regression test from T038 in `tests/test_main_window.py`: a DHD file with a valid CMD-HD signature and a damaged partition table keeps the red marker and the disk row and shows no partitions per US4/AC4, SC-007 (partial)
- [X] T054 Review the overlap warning logged in `read_partition_table` in `src/cmd_partitionscout/partition_table.py`, which no requirement asks for: keep and specify it, or remove it (unrequested)

## Phase 9: Convergence

- [X] T055 Close the project file via `Datei > Schließen` before `window.close()` in `test_damaged_partition_table_keeps_marker_and_disk_row` in `tests/test_main_window.py`; today the locked file object is only released by garbage collection and the test fails under `-W error::ResourceWarning` per T053 (partial)
