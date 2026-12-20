---

description: "Task list for 009-fix-partitionstabelle-referenz"
---

# Tasks: Partitionstabelle an Referenz (DirMaster) angleichen

**Input**: Design documents from `specs/009-fix-partitionstabelle-referenz/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/partition-table-view.md, quickstart.md

**Tests**: Ausdrücklich gefordert (spec.md FR-010, User Story 3). Testaufgaben stehen vor der jeweiligen Implementierung und müssen zuerst fehlschlagen.

**Organization**: Die Aufgaben sind nach User Story gruppiert. US1 und US2 sind unabhängig voneinander umsetzbar.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Kann parallel laufen (andere Datei, keine offenen Abhängigkeiten)
- **[Story]**: US1, US2, US3 aus spec.md

---

## Phase 1: Setup

**Purpose**: Testdaten-Verwaltung gemäß FR-009 und research.md R5

- [X] T001 Eintrag `test_data/empty_x64sc_.dhd` in `.gitignore` ergänzen, damit die ca. 32,5 MiB große Datei nicht eingecheckt wird (spec.md FR-009)
- [X] T002 [P] Referenzbilder `test_data/drive56.png` und `test_data/empty_x64sc_.png` zur Versionierung vormerken (`git add`). `test_data/empty_x64sc_.dhd` darf danach in `git status` nicht mehr als untracked erscheinen.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Modellfeld, das US2 benötigt. Für US1 ist diese Phase nicht nötig.

- [X] T003 `PartitionEntry` in `src/cmd_partitionscout/partition_model.py` um das Feld `extends_beyond_file_end: bool = False` als letztes Feld erweitern. Es muss als letztes Feld stehen und den Default haben, damit bestehende Konstruktoraufrufe gültig bleiben (data-model.md `PartitionEntry.extends_beyond_file_end`).

**Checkpoint**: `.venv/bin/python -m pytest` ist unverändert grün.

---

## Phase 3: User Story 1 – Partitionsnummern wie auf dem Gerät anzeigen (Priority: P1) 🎯 MVP

**Goal**: Die Spalte „Partitions-ID“ zeigt die Tabellenposition ab 0, wie DirMaster (contracts/partition-table-view.md, Abschnitt „Partitions-ID Contract“).

**Independent Test**: `test_data/drive56.dhd` öffnen. Die Tabelle zeigt `0 SYSTEM` und `1 NATIVE#01`.

### Tests for User Story 1

- [X] T004 [P] [US1] In `tests/test_partition_table_view.py` den bestehenden Test so umstellen, dass Spalte 0 `str(partition.partition_number)` erwartet. Die Fixtures haben `partition_id=7` und `partition_number=0`, erwartet wird also `"0"` statt `"7"`. Zusätzlich prüfen, dass `Qt.ItemDataRole.UserRole` weiterhin `partition_id` (7) enthält (data-model.md `PartitionEntry.partition_number`, `PartitionEntry.partition_id`).
- [X] T005 [P] [US1] In `tests/test_partition_table_view.py` einen Test ergänzen, der eine Lücke in der Nummerierung prüft: Partitionen mit `partition_number` 0 und 3 erzeugen in Spalte 0 die Werte `"0"` und `"3"`.
- [X] T006 [P] [US1] In `tests/test_main_window.py` einen GUI-Test ergänzen. Er öffnet `test_data/drive56.dhd` über den bestehenden gepatchten Dateidialog und prüft die Spalten 0–2 der Partitionstabelle gegen `[("0", "SYSTEM", "Systempartition"), ("1", "NATIVE#01", "Native")]`. Danach schließt er die Projektdatei explizit, wegen der strikten ResourceWarning-Prüfung.

### Implementation for User Story 1

- [X] T007 [US1] In `src/cmd_partitionscout/partition_table_view.py`, Methode `set_partitions`, als Wert für Spalte 0 `str(partition.partition_number)` statt `str(partition.partition_id)` setzen. `item.setData(Qt.ItemDataRole.UserRole, partition.partition_id)` bleibt unverändert (data-model.md `PartitionEntry.partition_number`, `PartitionEntry.partition_id`).

**Checkpoint**: T004–T006 sind grün. US1 ist eigenständig lieferbar.

---

## Phase 4: User Story 2 – Alle Partitionen gekürzter Images anzeigen (Priority: P1)

**Goal**: Partitionen, deren Datenbereich hinter dem Dateiende liegt, werden übernommen, markiert und protokolliert (spec.md FR-004, FR-005, FR-006).

**Independent Test**: Das synthetische, gekürzte Image mit der Struktur von `empty_x64sc_.dhd` liefert die Nummern 0–3. Slot 3 hat `extends_beyond_file_end=True`, und eine WARNING enthält „Dateiende“.

### Tests for User Story 2

- [X] T008 [US2] In `tests/test_partition_table.py` den Test `test_partition_ending_beyond_file_is_discarded` ersetzen durch `test_partition_ending_beyond_file_is_kept_and_logged`, mit `caplog` auf Logger `cmd_partitionscout.partition_table`. Erwartet werden:
  - Namen `["SYSTEM", "FITS", "TOO-BIG"]`;
  - `extends_beyond_file_end` mit den Werten `[False, False, True]`;
  - `"Dateiende"` und `"2"` (Partitionsnummer von TOO-BIG) in `caplog.text`.
- [X] T009 [US2] In `tests/test_partition_table.py` eine Hilfsfunktion `build_truncated_x64sc_like_image(tmp_path)` und den Test `test_truncated_image_like_empty_x64sc_keeps_all_partitions` ergänzen.
  - **Image**:
    - `CMD_HD_START = 384 * 512`, Tabellensektor-Offset 4 (Tabelle bei `0x40000`), 32 verkettete Sektoren.
    - Slot 0: SYSTEM, 0xFF, 384/144. Slot 1: `65280`, 0x01, 528/32640. Slot 2: `2`, 0x01, 33168/32640. Slot 3: `1581`, 0x04, 65808/1600.
    - Dateigröße 66.590 × 512 Bytes. Die Datei als Sparse-Datei schreiben (`truncate`), damit der Test schnell bleibt.
  - **Erwartet**:
    - `status == "success"`;
    - Nummern `[0, 1, 2, 3]`;
    - Namen `["SYSTEM", "65280", "2", "1581"]`;
    - Typnamen `["Systempartition", "Native", "Native", "1581"]`;
    - nur Slot 3 hat `extends_beyond_file_end`.
- [X] T010 [US2] In `tests/test_partition_table.py` prüfen, dass die Tests zu Spec 007 unverändert grün bleiben: `test_cyclic_table_is_rejected_without_loop`, `test_invalid_links_are_rejected`, `test_out_of_file_table_location_is_rejected`, `test_only_slot_zero_can_be_system_partition`, `test_system_partition_must_start_at_cmd_hd_start` (spec.md FR-006). Nur ändern, falls einer davon die Dateiende-Regel indirekt nutzt.
- [X] T011 [US2] In `tests/test_partition_table.py`, Test `test_overlapping_partitions_log_warning_without_changing_result`, zusätzlich prüfen, dass die Warnung die Partitionsnummern der überlappenden Einträge nennt (contracts/partition-table-view.md, Abschnitt „Log Contract“).

### Implementation for User Story 2

- [X] T012 [US2] In `src/cmd_partitionscout/partition_table.py`, Funktion `read_partition_table`:
  - Das `continue` bei `scsi_blocks_to_bytes(start_scsi_blocks + size_scsi_blocks) > file_size` entfernen.
  - Stattdessen `extends_beyond_file_end` berechnen und an `PartitionEntry` übergeben.
  - Bei `True` `logger.warning("Partition %d reicht über das Dateiende hinaus (Ende %d Bytes, Dateigröße %d Bytes)", partition_number, end_bytes, file_size)` ausgeben.
  - Die Prüfung erst nach der Systempartitions-Prüfung ausführen, damit für verworfene Systemeinträge keine Warnung erscheint.
  - Feld laut data-model.md `PartitionEntry.extends_beyond_file_end`.
- [X] T013 [US2] In `src/cmd_partitionscout/partition_table.py` die Überlappungswarnung auf `current.partition_number` und `following.partition_number` umstellen. Text: „Überlappende Partitionen erkannt: Partition %s und Partition %s“ (research.md R4).

**Checkpoint**: T008–T011 sind grün. US2 ist unabhängig von US1 lieferbar.

---

## Phase 5: User Story 3 – Regressionsschutz mit Referenzdateien (Priority: P2)

**Goal**: Echte Testdateien werden gegen die Referenzwerte geprüft. `empty_x64sc_.dhd` ist optional (spec.md FR-010).

**Independent Test**: `.venv/bin/python -m pytest -rs` läuft ohne lokale `empty_x64sc_.dhd` grün und zeigt den zugehörigen Test als SKIPPED.

- [X] T014 [P] [US3] In `tests/test_partition_table.py` den Test `test_real_drive56_contains_two_valid_partitions` anpassen:
  - `if not file_path.exists(): return` durch eine harte Erwartung ersetzen (`assert file_path.exists()`), denn die Datei ist versioniert.
  - Typnamen `["Systempartition", "Native"]` und `extends_beyond_file_end == [False, False]` ergänzen.
- [X] T015 [US3] In `tests/test_partition_table.py` den Test `test_real_empty_x64sc_matches_dirmaster_reference` ergänzen.
  - Fehlt `test_data/empty_x64sc_.dhd`, wird der Test mit `pytest.skip("test_data/empty_x64sc_.dhd ist nicht versioniert")` übersprungen.
  - Sonst `find_cmd_hd_signature` und `read_partition_table` ausführen und gegen die Referenztabelle in data-model.md (Abschnitt „Referenzdatensätze“) prüfen: Nummer, Name, Typname, Start, Größe, hinter Dateiende.
- [X] T016 [US3] In `tests/test_main_window.py` den GUI-Test aus T006 so erweitern, dass er analog `test_data/empty_x64sc_.dhd` prüft, mit Skip bei fehlender Datei. Erwartete Zeilen: `("0","SYSTEM","Systempartition")`, `("1","65280","Native")`, `("2","2","Native")`, `("3","1581","1581")`.

**Checkpoint**: Mit lokaler Datei laufen alle Tests grün. Ohne lokale Datei werden genau die `empty_x64sc_`-Tests übersprungen.

---

## Phase 6: Polish & Cross-Cutting Concerns

- [X] T017 Prüfen, ob `PartitionIdGenerator` und `partition_id` in `src/cmd_partitionscout/partition_model.py` weiterhin gebraucht werden (UserRole in `src/cmd_partitionscout/partition_table_view.py`). Sie bleiben laut spec.md FR-007 erhalten. Nur Kommentare bzw. Docstrings anpassen, die „Partitions-ID = angezeigte Nummer“ behaupten.
- [X] T018 Die vollständige Testsuite ausführen: `.venv/bin/python -m pytest -rs`. Sie muss grün sein, ohne ResourceWarnings.
- [X] T019 Die manuelle Prüfung aus `specs/009-fix-partitionstabelle-referenz/quickstart.md` durchführen. Beide Dateien in der App öffnen und mit `test_data/drive56.png` bzw. `test_data/empty_x64sc_.png` vergleichen.
- [X] T020 Status in `specs/009-fix-partitionstabelle-referenz/spec.md` auf „Implemented“ setzen und in `specs/008-partitions-tabellenansicht/contracts/partition-table-view.md` einen Verweis auf den geänderten Vertrag in `specs/009-fix-partitionstabelle-referenz/contracts/partition-table-view.md` ergänzen.

---

## Dependencies & Execution Order

- **Phase 1 (Setup)**: keine Abhängigkeiten.
- **Phase 2 (T003)**: blockiert US2 (T008–T013) und US3 (T014–T016, wegen `extends_beyond_file_end`). US1 hängt nicht davon ab.
- **US1 (Phase 3)**: unabhängig von Phase 2 und US2.
- **US2 (Phase 4)**: hängt von T003 ab.
- **US3 (Phase 5)**:
  - T014 und T015 hängen von US2 ab, wegen des Flags und weil sonst Slot 3 fehlt.
  - T016 hängt von US1 und US2 ab.
- **Polish (Phase 6)**: nach allen Stories.

Innerhalb jeder Story werden erst die Tests geschrieben und müssen fehlschlagen, dann folgt die Implementierung. T008, T009, T011, T012, T013, T014 und T015 betreffen dieselbe Datei bzw. Funktion und laufen deshalb sequenziell.

## Parallel Example

```text
# Nach Phase 1 parallel möglich:
T003 (partition_model.py)  |  T004 + T005 (test_partition_table_view.py)  |  T006 (test_main_window.py)

# US1 und US2 parallel durch zwei Personen:
Person A: T004 → T005 → T006 → T007
Person B: T003 → T008 → T009 → T010 → T011 → T012 → T013
```

## Implementation Strategy

1. **MVP**: Phase 1 und US1 (T001, T002, T004–T007). Die Nummern stimmen sofort mit DirMaster überein. Das ist für `drive56.dhd` bereits die vollständige Korrektur.
2. **Inkrement 2**: Phase 2 und US2 (T003, T008–T013). Die fehlende Partition „1581“ erscheint.
3. **Inkrement 3**: US3 (T014–T016) für die Regressionstests mit echten Dateien.
4. **Abschluss**: Phase 6.
