---

description: "Task list for Reste gelöschter Partitionen sichtbar machen"
---

# Tasks: Reste gelöschter Partitionen sichtbar machen

**Input**: Design documents from `/specs/029-geloeschte-partitionen/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/deleted-entries.md, quickstart.md

**Tests**: verlangt (FR-008, FR-010, FR-011). Je Geschichte erst Tests, dann Umsetzung.

**Organization**: Die Grundlage (Phase 2) erkennt Reste und legt sie getrennt von den Partitionen ab. US1 zeigt sie in der Tabelle, US2 im Analyse-Log, US3 als Umrandung in der Grafik. US4 ist unabhängig davon (Hinweis bei 0 Blöcken).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: parallel ausführbar (andere Datei, keine offene Abhängigkeit)
- **[Story]**: zugehörige User Story (US1–US4)

---

## Phase 1: Setup

- [X] T001 Ausgangslage festhalten: `.venv/bin/python -m pytest -q` laufen lassen, Zahl der Tests und Laufzeit notieren (Vergleich für SC-005), Ergebnis als Abschnitt „Ausgangslage“ in specs/029-geloeschte-partitionen/research.md

---

## Phase 2: Foundational (blockiert US1–US4)

**Zweck**: Reste erkennen und getrennt ablegen (research R1, R2, R3). Danach ist die Suite bis auf den in US2 umgestellten Zähltest grün. Ergebnis für echte Partitionen unverändert (FR-002).

### Tests

- [X] T002 [P] Tests für `entry_decision` in tests/test_partition_table.py: Typ `00` mit allen Bytes null bzw. Name nur aus `$A0` → `ENTRY_EMPTY`; Typ `00` mit Name, nur Start oder nur Größe → `ENTRY_DELETED`; Typ `00` mit nur Bytes 3–4 bzw. 24–29 ungleich null → `ENTRY_EMPTY`; Platz 0 mit Verkettungsbytes (Bytes 0–1) und sonst Nullen → `ENTRY_EMPTY`, Platz 0 mit Typ `00` und Name → `ENTRY_DELETED` (Spec-Edge-Case „Rest auf Platz 0“); übrige Fälle unverändert (contracts/deleted-entries.md „entry_decision“)
- [X] T003 Tests für `read_partition_table` in tests/test_partition_table.py: synthetische Tabelle mit Resten liefert `deleted` nach Nummer mit `DeletedEntry.partition_number`, `DeletedEntry.partition_name`, `DeletedEntry.start_scsi_blocks`, `DeletedEntry.size_scsi_blocks`, `DeletedEntry.byte_offset`, `DeletedEntry.raw_data` (data-model.md); `partitions`, `partition_id` und `order` gleich wie ohne Reste; `deleted` leer bei Abbruch (z. B. Verkettungsfehler)
- [X] T004 [P] Tests an echten Abbildern in tests/test_real_images.py: Reste je Abbild genau wie in research R1 (Nummer, Name, Start, Größe), alle anderen Abbilder ohne Reste; für `geloescht` Nummern und Namen gleich `scenario_values.deleted`; Partitionen, `partition_id`s und `overlapping_pairs` aller echten Abbilder unverändert (SC-001, SC-002)

### Umsetzung

- [X] T005 `DeletedEntry` in src/cmd_partitionscout/partition_model.py anlegen nach data-model.md `DeletedEntry` (alle Felder) und `PartitionTableResult.deleted` (Standard `()`) ergänzen
- [X] T006 `ENTRY_DELETED` in src/cmd_partitionscout/partition_table.py anlegen; `entry_decision` gibt bei Typ `00` je nach Name (Byte außer `$00`/`$A0`), Start und Größe `ENTRY_DELETED` oder `ENTRY_EMPTY` zurück (research R1, data-model.md „Eintragsarten“)
- [X] T007 `read_partition_table` in src/cmd_partitionscout/partition_table.py: bei `ENTRY_DELETED` einen `DeletedEntry` sammeln (ohne `PartitionIdGenerator`), bei Erfolg als `deleted` zurückgeben; `stopped(...)` lässt `deleted` leer (research R2)
- [X] T008 `TARGET_DELETED = "deleted"` in src/cmd_partitionscout/analysis_log.py anlegen nach data-model.md `LogTarget` (research R3)

**Checkpoint**: T002–T004 grün, übrige Suite unverändert grün.

---

## Phase 3: User Story 1 – Reste in der Partitionstabelle sehen (Priority: P1) 🎯 MVP

**Goal**: Reste als eigene, abgesetzte Zeilen mit Typ „gelöscht“ hinter den echten Partitionen.

**Independent Test**: `geloescht` öffnen → Zeilen 3 DRITTE (870, 1600) und 5 LETZTE (3153, 342) kursiv und gedämpft hinter den 5 Partitionen; `leer`/`alle_typen` ohne Rest-Zeilen.

### Tests

- [X] T009 [P] [US1] Tests in tests/test_partition_table_view.py: `set_partitions(partitions, volume_info, deleted)` hängt Rest-Zeilen nach Nummer hinter die Partitionen; Spalten nach research R4 (Volume/Layout/Systempartition „–“, Typ „gelöscht“, leerer Name „–“); Schrift kursiv, Textfarbe `PlaceholderText`; Tooltip; `UserRole` `None` und `DELETED_ROLE` = Nummer; `row_for_deleted_number`, `select_deleted_number` (ohne Signal), `selected_deleted_number`; Auswahl einer Rest-Zeile sendet `partition_selected(None)` und `deleted_entry_selected(n)`, Auswahl einer Partition danach `deleted_entry_selected(None)` (contracts/deleted-entries.md „Tabellenansicht“)
- [X] T010 [P] [US1] Test in tests/test_main_window.py: `geloescht` öffnen → Tabelle zeigt 5 Partitionen und Reste 3 und 5; bei fehlerhafter Tabelle (Mutation oder synthetisch) keine Rest-Zeilen

### Umsetzung

- [X] T011 [US1] src/cmd_partitionscout/partition_table_view.py: `DELETED_ROLE`, Parameter `deleted` in `set_partitions`, Rest-Zeilen nach research R4, Signal `deleted_entry_selected`, Methoden `row_for_deleted_number`, `select_deleted_number`, `selected_deleted_number`; `_on_item_selection_changed` sendet beide Signale nach contracts/deleted-entries.md; `selected_partition_id` gibt bei Rest-Zeilen `None` zurück
- [X] T012 [US1] src/cmd_partitionscout/main_window.py `_show_disk_set`: `partition_table_result.deleted` an `set_partitions` übergeben (nur bei gültiger Tabelle); `layouts` und `deleted` in Attributen merken, in `close_project_file` zurücksetzen; Reihenfolge der Auswertung unverändert (research R7)

**Checkpoint**: US1 unabhängig prüfbar (quickstart.md Szenarien 1, 4, 6 ohne Grafik und Log).

---

## Phase 4: User Story 2 – Reste im Analyse-Log (Priority: P1)

**Goal**: Jeder Rest ein Info-Eintrag mit Sprungziel; leere Einträge ohne Reste gezählt; Glossarbegriff.

**Independent Test**: `geloescht`, Reiter „Analyse“ → zwei Einträge „Rest einer gelöschten Partition“ mit Sprungziel; Klick wählt die Zeile; Ergebnis „5 Partitionen gefunden, dazu 2 Reste gelöschter Partitionen.“

### Tests

- [X] T013 [P] [US2] Tests in tests/test_analysis_log.py: Einträge für Reste von `geloescht` und `folgesektoren` (Text, Stufe Info, Werte mit Dateiversatz und `Byte $00`, `LogTarget(TARGET_DELETED, n)`); Rest ohne Namen („ohne Namen“); fehlerhafte Tabelle mit Rest vor dem Abbruch („wird wegen des Fehlers nicht angezeigt“, kein Sprungziel); Ergebnissatz mit 1 und mehreren Resten, ohne Reste unverändert; Ergebnisschritt „Reiter „Partitionen“: … Partitionen und … Reste gelöschter Partitionen in der Tabelle.“ bei `geloescht`, ohne Reste unverändert; Glossar „gelöschte Partition“ erscheint beim ersten Rest; `analyse()` bleibt in der Pipeline gleich (contracts/deleted-entries.md „Analyse-Log“)
- [X] T014 [P] [US2] tests/test_real_images.py `test_log_counts_deleted_entries_as_empty_entries` umstellen (research R8): neuer Name, z. B. `test_log_lists_deleted_entries_separately`; je Sektor leere Einträge + Reste + übrige = 8; leere Einträge ohne Reste gezählt; Reste-Einträge entsprechen `scenario_values.deleted` bzw. `result.deleted`
- [X] T015 [P] [US2] Abdeckungsregel in tests/log_coverage.py um Reste erweitern (research R8, Punkt 1): je `table.deleted` genau ein Eintrag mit `TARGET_DELETED` und Stufe Info, kein Eintrag mit `TARGET_DELETED` ohne Rest
- [X] T016 [P] [US2] Test in tests/test_main_window.py: Log-Eintrag mit `TARGET_DELETED` aktivieren → Reiter Partitionstabelle, Zeile des Rests ausgewählt; unbekannte Nummer → keine Änderung

### Umsetzung

- [X] T017 [US2] `_step_partition_table` in src/cmd_partitionscout/analysis_log.py: Zweig `ENTRY_DELETED` mit Eintrag nach contracts/deleted-entries.md (beide Fälle gültig/fehlerhaft, „ohne Namen“), Zählung leerer Einträge ohne Reste, Ergebnissatz mit Zahl der Reste aus `result.deleted` (Einzahl/Mehrzahl); dazu `_step_result` in src/cmd_partitionscout/analysis_log.py: Zeile „Reiter „Partitionen““ nennt Partitionen und Reste (contracts/deleted-entries.md, Zeile „Ergebnisschritt“)
- [X] T018 [US2] `GLOSSARY` und `_GLOSSARY_PATTERNS` in src/cmd_partitionscout/analysis_log.py um „gelöschte Partition“ ergänzen (Text und Muster research R6)
- [X] T019 [US2] `_on_log_target` in src/cmd_partitionscout/main_window.py: Zweig `TARGET_DELETED` nach contracts/deleted-entries.md „MainWindow“ (Reiter wechseln, `select_deleted_number`, danach `_on_table_deleted_selected` sobald US3 umgesetzt ist; bis dahin nur Auswahl)
- [X] T020 [P] [US2] tools/vice_testdata/evaluate.py: Docstring um Spec 029 ergänzen (Reste kommen über `result.deleted` und `entry_decision` ins Log, keine Pipeline-Änderung, research R7)

**Checkpoint**: Suite wieder vollständig grün; quickstart.md Szenario 3.

---

## Phase 5: User Story 3 – Früheren Bereich in der Grafik andeuten (Priority: P2)

**Goal**: Auswahl eines Rests → blaue gestrichelte Umrandung über seinem früheren Bereich, auf allen betroffenen Datenträgern; sonst keine Reste in der Grafik.

**Independent Test**: `geloescht`, Zeile 3 auswählen → Umrandung über Block 870–2469; Klick auf eine Partition in der Grafik → Umrandung weg, Partition ausgewählt.

### Tests

- [X] T021 [P] [US3] Tests für `deleted_ranges` in tests/test_disk_set.py: Rest auf einem Datenträger, über eine Grenze (`luns_loeschen` Rest 1 GRENZE bzw. synthetisch mit tests/lun_fixtures.py), ganz außerhalb aller Datenträger (`{}`), Größe 0 (`{}`); gleiche Teile wie `split_partitions` für eine Partition mit denselben Werten (contracts/deleted-entries.md „deleted_ranges“)
- [X] T022 [P] [US3] Tests in tests/test_partition_bar.py: `set_deleted_range` und `deleted_outline_rect` — Rechteck von x(Start) bis x(Ende) über mehrere Abschnitte samt Lücken, anteilig innerhalb eines Abschnitts und bei verkürzten Abschnitten (`display_blocks`), `None` ohne Überdeckung oder ohne Bereich; `segment_at`/Klick und Tooltip unverändert
- [X] T023 [P] [US3] Tests in tests/test_disk_view.py: `show_deleted_ranges` verteilt auf die Balken; `select_key` mit Schlüssel, `clear_selection` und `set_disks` setzen zurück
- [X] T024 [P] [US3] Tests in tests/test_main_window.py: `geloescht` Rest 3 auswählen → Umrandung im Balken von Datenträger 0, keine Auswahl in der Grafik; Klick auf Abschnitt bzw. Auswahl einer Partition in der Tabelle bzw. Esc → Umrandung weg; Log-Sprung zu Rest zeigt Umrandung; `luns_loeschen` Rest 1 → Umrandung auf zwei Datenträgern; Rest mit Größe 0 (synthetisch) auswählen → keine Umrandung (Spec-Edge-Case)

### Umsetzung

- [X] T025 [US3] `deleted_ranges(layouts, entry)` in src/cmd_partitionscout/disk_set.py nach research R5 Punkt 1 (vorübergehender `PartitionEntry` aus `DeletedEntry.start_scsi_blocks` und `DeletedEntry.size_scsi_blocks`, data-model.md; `split_partitions`; Rückgabe nach data-model.md „Grafik“)
- [X] T026 [US3] src/cmd_partitionscout/partition_bar.py: `DELETED_OUTLINE_COLOR`, `set_deleted_range`, `deleted_range`, `deleted_outline_rect`; Zeichnen in `paintEvent` nach allen Abschnitten (gestrichelt, 2 px, research R5 Punkt 2); `set_segments` lässt den Bereich unverändert
- [X] T027 [US3] src/cmd_partitionscout/disk_view.py: `show_deleted_ranges`, `deleted_ranges`; Zurücksetzen in `select_key` (Schlüssel ≠ `None`), `clear_selection`, `_rebuild`; Scrollen zur ersten betroffenen Zeile (research R5 Punkt 3)
- [X] T028 [US3] src/cmd_partitionscout/main_window.py: `deleted_entry_selected` mit `_on_table_deleted_selected` verbinden (research R5 Punkt 4, contracts/deleted-entries.md „MainWindow“); `_on_log_target` ruft es für `TARGET_DELETED` auf; `clear_partition_selection` hebt auch die Auswahl eines Rests auf

**Checkpoint**: quickstart.md Szenarien 2 und 5.

---

## Phase 6: User Story 4 – Hinweis bei Partitionen mit 0 Blöcken (Priority: P3)

**Goal**: Übernommene Partition mit 0 Blöcken → Hinweis im Log mit Sprungziel; Anzeige unverändert.

**Independent Test**: Mutation `alle_typen-groesse-null` → 8 Partitionen, Hinweis „Sie ist laut Partitionstabelle 0 Blöcke groß.“ an Partition 4.

### Tests

- [X] T029 [P] [US4] Tests in tests/test_analysis_log.py: synthetische Partition mit Größe 0 → `HINT` mit Satz und `TARGET_PARTITION`; Rest mit Größe 0 bekommt keinen solchen Hinweis; echte Abbilder ohne diesen Hinweis
- [X] T030 [P] [US4] Abdeckungsregel in tests/log_coverage.py um 0 Blöcke erweitern (research R8, Punkt 2)
- [X] T031 [P] [US4] tests/mutations.py: Katalogeintrag `alle_typen-groesse-null` ohne `open_item`, erwartet `HINT`, Text „0 Blöcke groß“, `hints: 1` (research R8)

### Umsetzung

- [X] T032 [US4] `_step_partition_table` in src/cmd_partitionscout/analysis_log.py: übernommene Partition mit `size_scsi_blocks == 0` → `HINT` „… – übernommen. Sie ist laut Partitionstabelle 0 Blöcke groß.“ mit Sprungziel (research R9, contracts/deleted-entries.md)

**Checkpoint**: quickstart.md Szenario 7.

---

## Phase 7: Polish & Cross-Cutting Concerns

- [X] T033 [P] tests/mutations.py Katalogeintrag `alle_typen-typ-null`: Kommentar präzisieren („ergibt einen Rest“) und in tests/test_mutations.py prüfen, dass genau ein Rest Nummer 4 entsteht (research R8)
- [X] T034 Ganze Suite inkl. Mutationstests (`.venv/bin/python -m pytest -q`): keine Abstürze, keine Hänger, Tests mit den Sollwerten des Generators (`expected_hints`, `expected.json`) unverändert grün (FR-012), Laufzeit gegen Ausgangslage aus T001 höchstens 5 s länger (SC-005); Ergebnis als Abschnitt „Nachmessung“ in specs/029-geloeschte-partitionen/research.md
- [X] T035 quickstart.md-Szenarien 1–7 von Hand bzw. per Bildschirmfoto in der Anwendung prüfen (specs/029-geloeschte-partitionen/quickstart.md); Abweichungen beheben oder in research.md vermerken
- [X] T036 [P] docs/OFFENE_PUNKTE.md: Punkte „Reste gelöschter Partitionen in der Anwendung sichtbar machen“ und „Partitionen mit 0 Blöcken“ abhaken mit Datum und Verweis auf `specs/029-geloeschte-partitionen/` (FR-013)
- [X] T037 [P] Status in specs/029-geloeschte-partitionen/spec.md auf „Implemented“ setzen

---

## Dependencies & Execution Order

- **Phase 1 → Phase 2**: Ausgangslage vor jeder Änderung.
- **Phase 2** blockiert US1–US4 (alle brauchen `result.deleted` bzw. `ENTRY_DELETED`, `TARGET_DELETED`).
- **US1** vor **US3**: die Umrandung hängt an der Auswahl in der Tabelle (T011 → T028).
- **US2** unabhängig von US1 im Log; der Sprung (T019) braucht T011. T019 wird mit T028 vervollständigt.
- **US4** hängt von Phase 2 ab (T029 prüft einen Rest mit Größe 0 und braucht `DeletedEntry`/`ENTRY_DELETED`). Gleiche Datei wie T017 (`analysis_log.py`), daher nicht parallel zu T017.
- **Polish** nach allen Geschichten.

### Within Each Story

Tests zuerst (sollen fehlschlagen), dann Umsetzung in der angegebenen Reihenfolge.

## Parallel Example

```text
Phase 2 Tests:  T002, T003 (gleiche Datei – nacheinander), T004 parallel dazu
US1 Tests:      T009 ‖ T010
US2 Tests:      T013 ‖ T014 ‖ T015 ‖ T016
US3 Tests:      T021 ‖ T022 ‖ T023 ‖ T024
US4 Tests:      T029 ‖ T030 ‖ T031
Polish:         T033 ‖ T036 ‖ T037
```

## Implementation Strategy

1. **MVP**: Phase 1, Phase 2, US1 → Reste sind in der Tabelle sichtbar.
2. **US2** direkt danach, weil CLAUDE.md verlangt, dass Log und Ansichten nicht auseinanderlaufen (MVP und US2 zusammen ausliefern).
3. **US3** (Grafik) als Ergänzung.
4. **US4** als kleiner Zusatz (unabhängig von US1–US3, braucht nur Phase 2).
5. Polish: Messung, Handprüfung, offene Punkte.
