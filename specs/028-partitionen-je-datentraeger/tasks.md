---

description: "Task list for Lage der Partitionen je Datenträger prüfen"
---

# Tasks: Lage der Partitionen je Datenträger prüfen

**Input**: Design documents from `/specs/028-partitionen-je-datentraeger/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/placement.md, quickstart.md

**Tests**: verlangt (FR-009, FR-011). Je Geschichte erst Tests, dann Umsetzung.

**Organization**: Die Grundlage (Phase 2) baut Funktion, Durchreichung in Log, Grafik und Abdeckungsregel. Jede Geschichte fügt ihre Gründe hinzu: US1 (a)/(d), US2 (b), US3 (c).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: parallel ausführbar (andere Datei, keine offene Abhängigkeit)
- **[Story]**: zugehörige User Story (US1, US2, US3)

---

## Phase 1: Setup

- [X] T001 Ausgangslage festhalten: `.venv/bin/python -m pytest -q` laufen lassen, Zahl der Tests und Laufzeit notieren (Vergleich für SC-005), Ergebnis als Abschnitt „Ausgangslage“ in specs/028-partitionen-je-datentraeger/research.md

---

## Phase 2: Foundational (blockiert alle Geschichten)

**Zweck**: einzige Quelle für die Gründe und ihre Durchreichung (research R2, R5, R7, R8). Danach ist die Suite erst mit US1 wieder vollständig grün, weil der alte „reicht über“-Eintrag ersetzt wird.

- [X] T002 `PlacementReason` in src/cmd_partitionscout/disk_set.py anlegen nach data-model.md `PlacementReason.kind`, `PlacementReason.block`, `PlacementReason.file_names` (Konstanten für die fünf Arten) mit Eigenschaft `text` nach contracts/placement.md, Tabelle „Sätze“ (Einzahl/Mehrzahl bei `missing_disk` und `not_in_map`)
- [X] T003 `partition_placements(layouts, parts_by_disk)` in src/cmd_partitionscout/disk_set.py als Rahmen anlegen nach data-model.md „Partition placements“: Segmente je Datenträger mit `build_disk_segments` (ohne `placements`), Gründe je Partition sammeln, nach `PlacementReason.block` sortieren, benachbarte gleiche Arten zusammenfassen (`PlacementReason.file_names` ohne Doppelte), nur Partitionen mit Gründen zurückgeben; zunächst ohne Zuordnungsregeln (folgen in US1–US3)
- [X] T004 `DiskSegment.placement_notes` in src/cmd_partitionscout/partition_layout.py ergänzen nach data-model.md `DiskSegment.placement_notes`; `build_disk_segments(layout, disk_index, parts, placements=None)` in src/cmd_partitionscout/disk_set.py setzt sie für Partitionssegmente aus `PlacementReason.text`
- [X] T005 `segment_tooltip` in src/cmd_partitionscout/partition_layout.py: mit `placement_notes` je Satz eine Zeile „⚠ {Satz}“, dafür ohne `TRUNCATED_NOTE`/`BEHIND_TABLE_END_NOTE`; ohne `placement_notes` unverändert (contracts/placement.md „Tooltip“)
- [X] T006 src/cmd_partitionscout/main_window.py `_show_disk_set`: nach `split_partitions` `placements = partition_placements(layouts, parts_by_disk)` und an `build_disk_segments` übergeben; Reihenfolge sonst unverändert (research R7)
- [X] T007 src/cmd_partitionscout/analysis_log.py: `build_open_log` berechnet `partition_placements(layouts, parts_by_disk)` und übergibt sie an `_step_partition_table(result, dev_block, placements=…)`; Eintrag einer übernommenen Partition mit Gründen = `HINT` „{Beschreibung} – übernommen. {Sätze}“ mit Sprungziel, ohne Gründe `INFO`; Zweig über `extends_beyond_file_end` entfernen (contracts/placement.md „Analyse-Log“)
- [X] T008 `GLOSSARY` und `_GLOSSARY_PATTERNS` in src/cmd_partitionscout/analysis_log.py um „nicht erreichbar“ ergänzen (research R8)
- [X] T009 [P] `analyse()` in tests/test_analysis_log.py gibt zusätzlich `placements=partition_placements(layouts, parts)` in `sources` zurück; Pipeline sonst unverändert. tools/vice_testdata/evaluate.py prüfen: keine Änderung nötig (research R7), das im Docstring von `evaluate` vermerken
- [X] T010 tests/log_coverage.py: Prüfung über `extends_beyond_file_end` ersetzen durch die Regel je Partition aus research R8 (Partition mit `truncated` in einem Segment ⇔ genau ein `HINT` mit Sprung zu ihr, der die Sätze aus `sources["placements"]` enthält)
- [X] T011 [P] Tests für den Rahmen in tests/test_disk_set.py: Sortierung, Zusammenfassen, leere Rückgabe ohne Partitionen; in tests/test_partition_layout.py: Tooltip mit und ohne `placement_notes`

**Checkpoint**: Rahmen steht; die Gründe fehlen noch.

---

## Phase 3: User Story 1 – Partition hinter dem Ende einer Datei (P1) 🎯 MVP

**Goal**: Gründe (a) `behind_file_end` und (d) `behind_all_files` (research R3, R4)

**Independent Test**: `hinter_dateiende` (`D81` ab Block 2048) und Mutation `luns_grenze-dhd-halbiert` zeigen den Hinweis mit Datei und Block; die übrigen echten Abbilder keinen.

### Tests für US1

- [X] T012 [P] [US1] tests/test_disk_set.py: `partition_placements` für (a) synthetisch (gekürzte Datei in der Mitte, `tests/lun_fixtures.py`), für (d) ohne Endmarke, keine Gründe bei 0 Blöcken, bei toleriertem Block-Loch und bei angebrochenem letzten Block; echtes Abbild `hinter_dateiende` → `D81`, `behind_file_end`, Block 2048
- [X] T013 [P] [US1] tests/test_analysis_log.py: `hinter_dateiende` Log-Eintrag „… reicht über das Ende der Datei hinter_dateiende.dhd hinaus (ab Block 2048).“ (HINT, Ziel `D81`); bisherige Tests auf „Sie reicht über das Ende der vorhandenen Dateien hinaus“ (u. a. Zeile mit `endswith`) auf die neuen Sätze umstellen; Glossar „nicht erreichbar“ nur bei Gründen (c)

### Umsetzung US1

- [X] T014 [US1] Zuordnung (a) und (d) in `partition_placements` in src/cmd_partitionscout/disk_set.py nach research R3: `unstored_from_blocks` → `behind_file_end`; `missing_from_blocks` auf vorhandenem Datenträger mit `owned_end_block is None` → `behind_all_files`; Block global = `layout.start_block` + lokaler Wert
- [X] T015 [US1] tests/mutations.py: Merkmal `beyond` aus den Gründen berechnen (Partitionsnummern mit mindestens einem Grund, über `partition_placements`), Eintrag `luns_grenze-dhd-halbiert` auf das neue Ergebnis umstellen (Stichwort „über das Ende der Datei luns_grenze.dhd“, `open_item` entfernen); übrige Einträge mit `beyond` prüfen und jede Änderung nach research R3 begründen (Kommentar am Eintrag)
- [X] T016 [US1] Volle Suite laufen lassen; `hinter_dateiende` muss mit unveränderten `expected_hints` grün sein (research R9)

**Checkpoint**: US1 vollständig; Suite grün.

---

## Phase 4: User Story 2 – Partitionen auf einem fehlenden Datenträger (P1)

**Goal**: Grund (b) `missing_disk`, gleich in der Mitte und am Ende der Laufwerkstabelle

**Independent Test**: Mutationen `luns_grenze-s10-fehlt` (`GRENZE`, `D81`, `ZWEITE`) und `luns_grenze-s01-fehlt` (`ZWEITE`, `D41`) nennen den fehlenden Datenträger.

### Tests für US2

- [X] T017 [P] [US2] tests/test_disk_set.py: (b) synthetisch (fehlende Datei in der Mitte und am Ende), Zusammenfassen mehrerer fehlender Datenträger in einem Satz, Partition über vorhandenen und fehlenden Datenträger → nur (b)
- [X] T018 [P] [US2] tests/test_analysis_log.py: Log-Einträge für `luns_grenze` ohne `.s10` und ohne `.s01` (Kopie über `real_set_copy`), Stufe HINT, Fehler „Datei fehlt“ am Datenträger unverändert

### Umsetzung US2

- [X] T019 [US2] Zuordnung (b) in `partition_placements` in src/cmd_partitionscout/disk_set.py: Teilstück auf `layout.missing` → `missing_disk` ab Start des Teilstücks, `PlacementReason.file_names` = Dateiname des Datenträgers
- [X] T020 [US2] tests/mutations.py: Eintrag `luns_grenze-s10-fehlt` (`beyond` = Partitionen auf `.s10`, Stichwort „fehlenden Datenträger luns_grenze.s10“, `open_item` entfernen) und `luns_grenze-s01-fehlt` und weitere Fehlt-Einträge anpassen

**Checkpoint**: US1 und US2 grün.

---

## Phase 5: User Story 3 – Datenträger außerhalb der Laufwerkstabelle (P2)

**Goal**: Grund (c) `not_in_map` und `behind_table_end`, gestrichelte Umrandung außerhalb der Laufwerkstabelle

**Independent Test**: `luns_entfernt` mit `.s10` (`ZWEITE` ab 12288, `D41` ab 14416, `not_in_map`) und ohne `.s10` (`behind_table_end`).

### Tests für US3

- [X] T021 [P] [US3] tests/test_disk_set.py: `not_in_map` an `luns_entfernt`; `behind_table_end` an `luns_entfernt` ohne `.s10` und synthetisch für „nicht genutzt“ (letzter Datenträger kürzer eingetragen als seine Datei, Partition darin); `truncated` für Segmente auf Datenträgern außerhalb der Tabelle, nicht für 0/0
- [X] T022 [P] [US3] tests/test_analysis_log.py: Log-Einträge für `luns_entfernt` mit und ohne `.s10`, Glossar „nicht erreichbar“
- [X] T023 [P] [US3] tests/test_main_window.py: `luns_entfernt` öffnen; Segmente von `ZWEITE`/`D41` auf `.s10` haben `truncated`, Tooltip enthält den Satz aus dem Log

### Umsetzung US3

- [X] T024 [US3] Zuordnung (c) in `partition_placements` in src/cmd_partitionscout/disk_set.py: Teilstück auf vorhandenem Datenträger mit `not in_drive_map` (nicht 0/0) → `not_in_map`; `unused_from_blocks` → `behind_table_end`; `missing_from_blocks` auf vorhandenem Datenträger mit bekanntem `owned_end_block` → `behind_table_end` (research R3)
- [X] T025 [US3] `build_disk_segments` in src/cmd_partitionscout/disk_set.py: `truncated` zusätzlich für Teilstücke auf Datenträgern außerhalb der Laufwerkstabelle (data-model.md `DiskSegment.truncated`)
- [X] T026 [US3] Erwartete Hinweise von `luns_entfernt` ergänzen um die Teiltexte für `ZWEITE` und `D41` (research R9): `expected_hints` in tools/vice_testdata/scenarios/luns_entfernt.toml und gleichlautend in test_data/real/luns_entfernt.expected.json (Format wie `build_expected`)
- [X] T027 [US3] tests/test_real_images.py: `luns_entfernt` mit neuen erwarteten Hinweisen grün; Test ohne `.s10` (Kopie) mit zwei Hinweisen „über das Ende der Laufwerkstabelle“

**Checkpoint**: alle Geschichten grün.

---

## Phase 6: Polish & Cross-Cutting

- [X] T028 Abdeckungs- und Mutationstests komplett laufen lassen (Katalog, systematischer Durchlauf, Stichprobe im Hauptfenster): keine Abstürze, keine Hänger, Abdeckungsregel grün (SC-001, SC-005)
- [X] T029 Volle Suite: Laufzeit gegen T001 vergleichen (höchstens 5 s langsamer), Ergebnis in specs/028-partitionen-je-datentraeger/research.md
- [X] T030 [P] Prüfen, dass bei allen echten Abbildern außer `luns_entfernt` die Zahl der Hinweise gleich bleibt (SC-002), Ergebnis in research.md
- [X] T031 [P] Docstrings und Kommentare: Moduldocstring in src/cmd_partitionscout/disk_set.py (Spec 028), Verweis in `available_end_blocks`/`read_partition_table`, dass das Log das Kennzeichen nicht mehr nutzt (research R6)
- [X] T032 Optional mit VICE: `.venv/bin/python -m tools.vice_testdata build luns_entfernt` meldet `UNVERÄNDERT`; Ergebnis in research.md (falls ohne VICE übersprungen, dort vermerken)
- [X] T033 docs/OFFENE_PUNKTE.md: Punkte „Partition reicht über das Ende ihrer Datei“ und „Partitionen auf fehlenden Datenträgern“ abhaken mit Verweis auf Spec 028; Status in specs/028-partitionen-je-datentraeger/spec.md auf „Implemented“
- [X] T034 quickstart.md durchgehen: jede Erwartung der Tabelle durch einen Test abgedeckt; Hauptfenster einmal mit `luns_entfernt` ansehen (Umrandung, Tooltip, Sprung aus dem Log) — Erwartungen durch Tests abgedeckt; Hauptfenster nur automatisch geprüft (offscreen, `test_real_luns_entfernt_frames_unreachable_parts_with_the_log_sentence`), Ansicht von Hand steht aus

---

## Dependencies & Execution Order

- Phase 1 → Phase 2 → US1 → US2 → US3 → Phase 6
- US2 und US3 hängen fachlich nur von Phase 2 ab, teilen aber `partition_placements` und tests/mutations.py mit US1. Deshalb nacheinander.
- Innerhalb einer Geschichte: Tests [P] zuerst (müssen fehlschlagen), dann Umsetzung in Reihenfolge.
- T026 und T027 gehören zusammen (Sollwerte und Test).

## Parallel Example

```text
# Phase 2, nach T002–T008:
T009 analyse() erweitern   |   T011 Rahmentests
# US3, Tests:
T021 test_disk_set   |   T022 test_analysis_log   |   T023 test_main_window
```

## Implementation Strategy

1. **MVP**: Phase 1, Phase 2, US1. Danach ersetzt der Hinweis je Datenträger die alte Warnung, `hinter_dateiende` und `dhd-halbiert` sind abgedeckt.
2. US2 beseitigt die ungleiche Wirkung bei fehlenden Datenträgern.
3. US3 deckt `luns_entfernt` ab und ändert als einzige Geschichte die Grafik (Umrandung) und die Sollwerte.
4. Nach jeder Geschichte volle Suite; Commit nur auf ausdrücklichen Wunsch.
