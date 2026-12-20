# Tasks: CMD-HD-Images mit weiteren SCSI-LUN-Dateien

**Input**: Design documents from `/specs/012-cmd-hd-scsi-luns/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Das Projekt nutzt durchgängig pytest (offscreen); plan.md fordert synthetische LUN-Sets. Testaufgaben sind enthalten.

## Format: `[ID] [P?] [Story] Description`

## Phase 1: Setup

- [X] T001 Bestehende Testsuite als Ausgangsbasis ausführen (`QT_QPA_PLATFORM=offscreen .venv/bin/pytest`) und Ergebnis festhalten
- [X] T002 [P] Hilfsfunktionen zum Erzeugen synthetischer DHD/LUN-Sets (Signatur bei X=0, Laufwerkstabelle an $500 gemäß data-model.md `DriveMapEntry.scsi_id`/`.lun`/`.start_block`, Partitionstabelle, LUN-Dateien beliebiger Größe) in tests/lun_fixtures.py anlegen

---

## Phase 2: Foundational (blockiert alle Stories)

- [X] T003 `LunFile`, `DriveMapEntry`, `DiskNote`, `DiskLayout`, `PartitionPart` als frozen Dataclasses gemäß data-model.md (`LunFile.scsi_id`, `LunFile.lun`, `LunFile.size_bytes`, `DiskLayout.path`, `DiskLayout.owned_end_block`, `DiskLayout.display_blocks`, `PartitionPart.part_number`, `PartitionPart.part_count`) in src/cmd_partitionscout/disk_set.py anlegen
- [X] T004 `find_lun_files(dhd_path)` nach VICE-Regel (contracts/disk-set.md) in src/cmd_partitionscout/disk_set.py implementieren
- [X] T005 `read_drive_map(path, cmd_hd_start_bytes)` mit Filterregeln aus data-model.md `DriveMapEntry` in src/cmd_partitionscout/disk_set.py implementieren
- [X] T006 `build_disk_layouts(lun_files, drive_map, partitions)` inkl. Bereich, angezeigter Länge und Hinweisen (`DiskNote`-Arten) sowie `available_end_blocks(layouts)` in src/cmd_partitionscout/disk_set.py implementieren
- [X] T007 [P] Tests für `find_lun_files` (s/S-Schreibweise, `.s00`, `.s70`, falscher Basisname, Lücken) und `read_drive_map` (drive56-Werte, $FF, ungültige/doppelte Einträge, zu kurze Datei) in tests/test_disk_set.py
- [X] T008 [P] Tests für `build_disk_layouts` (Tabelle, nicht eingetragen → angehängt, ohne Tabelle lückenlos, Datei fehlt mittig/letzter, kürzer, länger, kein Vielfaches von 512, leere Datei) in tests/test_disk_set.py
- [X] T009 `VirtualDisk` um `scsi_id`, `lun`, `file_name`, `missing`, `display_size_bytes`, `notes`, `segments` (data-model.md `VirtualDisk`) erweitern und `DiskList.maximum_size_bytes` auf angezeigte Größe umstellen in src/cmd_partitionscout/disk_model.py

**Checkpoint**: Datenträgerliste ohne Qt getestet.

---

## Phase 3: User Story 1 – Alle LUN-Datenträger sehen (P1) 🎯 MVP

**Goal**: Eine Zeile je Datenträger mit vierzeiligem Infobereich, scrollbar, Marker nur auf Datenträger 0.

**Independent Test**: `drive56/drive56.dhd` öffnen → 56 Zeilen in ID/LUN-Reihenfolge mit ID/LUN, Dateiname und Größe.

- [X] T010 [US1] `DiskView` in eine vertikale `QScrollArea` (horizontal aus) einbetten, ohne die Größenregeln aus 004/005 zu brechen, in src/cmd_partitionscout/disk_view.py
- [X] T011 [US1] `DiskRowWidget`-Infobereich: Labels „Datenträger N“, „ID x · LUN y“, Dateiname (elidiert), Größe bzw. „Datei fehlt …“, ⚠-Hinweise, Tooltip mit Langtexten; Zeilenhöhe anpassen; Balkenbreite aus `display_size_bytes` in src/cmd_partitionscout/disk_view.py
- [X] T012 [US1] `MainWindow.open_project_file` auf `find_lun_files`/`read_drive_map`/`build_disk_layouts` umstellen; eine `VirtualDisk` je `DiskLayout`, `cmd_hd_result` nur für Datenträger 0, in src/cmd_partitionscout/main_window.py
- [X] T013 [P] [US1] Tests: Infobereich-Texte, Hinweis-Tooltip, Scrollfläche, Breite relativ zur angezeigten Länge, Marker nur auf Datenträger 0 in tests/test_disk_view.py
- [X] T014 [P] [US1] Tests: Öffnen eines synthetischen Sets zeigt eine Zeile je Datei in ID/LUN-Reihenfolge; ohne LUN-Dateien wie bisher eine Zeile; optionaler Test mit `test_data/drive56/` (56 Zeilen, s67 „nicht in Laufwerkstabelle“, skip wenn fehlend) in tests/test_main_window.py

**Checkpoint**: Mehrere Datenträger sichtbar.

---

## Phase 4: User Story 2 – Partitionen über alle Datenträger zuordnen (P1)

**Goal**: Partitionsteile je Datenträger, gemeinsame Auswahl, Scrollen, Spalten Volume/Layout.

**Independent Test**: Synthetisches Set mit Partition über die Grenze `.dhd`/`.s01` → zwei Teile „(Teil 1/2)“, „(Teil 2/2)“, Tabelle „Datenträger 0 Partition 1“/„Übergreifend“.

- [X] T015 [US2] `split_partitions(layouts, partitions)` und `volume_info(parts_by_disk)` (contracts/disk-set.md) in src/cmd_partitionscout/disk_set.py
- [X] T016 [US2] `DiskSegment` um `disk_index`, `part_number`, `part_count`, `missing_from_blocks`, `disk_numbers` (data-model.md `DiskSegment`) erweitern; Keys für Nicht-Partitionen `(kind, disk_index, start)`; `build_disk_segments(layout, disk_index, parts)` mit FREE/MISSING/OVERLAP und `segment_label_lines`/`segment_tooltip` für „(Teil x/n)“ in src/cmd_partitionscout/partition_layout.py
- [X] T017 [US2] `disk_segments(disk)` nutzt `VirtualDisk.segments`, falls gesetzt; `DiskView.ensure_key_visible(key)` in src/cmd_partitionscout/disk_view.py
- [X] T018 [US2] `PartitionTableView`: Spalten „Volume“, „Layout“ vorne, `set_partitions(partitions, volume_info=None)`; `row_for_partition_id` über die UserRole unverändert in src/cmd_partitionscout/partition_table_view.py
- [X] T019 [US2] `MainWindow`: Segmente je Datenträger erzeugen, Volume-Info an die Tabelle, bei Tabellenauswahl `ensure_key_visible` in src/cmd_partitionscout/main_window.py
- [X] T020 [P] [US2] Tests `split_partitions`, `volume_info`, `build_disk_segments` (Teil x/n, 3 Datenträger, leerer Datenträger ganz frei, Keys eindeutig) in tests/test_disk_set.py und tests/test_partition_layout.py
- [X] T021 [US2] Tests Spalten/Volume/Layout und Anpassung bestehender Tests mit Spaltenindizes in tests/test_partition_table_view.py und tests/test_main_window.py
- [X] T022 [P] [US2] Tests: Klick auf Teil wählt alle Teile + Tabellenzeile, Tabellenauswahl scrollt zur Zeile, Esc hebt alles auf in tests/test_main_window.py

**Checkpoint**: Partitionen korrekt über Datenträger verteilt.

---

## Phase 5: User Story 3 – Fehlende und unstimmige Bereiche (P2)

**Goal**: „Nicht vorhanden“ rot schraffiert, Überlagerung, „Überlappt“, Legende, Bezug Blockraum-Ende.

**Independent Test**: `test_data/drive56.dhd` → 55 Zeilen, 54 „Datei fehlt“; `empty_x64sc_.dhd` → Partition 3 verlängert und rot überlagert.

- [X] T023 [US3] `read_partition_table(path, cmd_hd_start_bytes, available_end_bytes=None)` – `PartitionEntry.extends_beyond_file_end` bezogen auf das Ende des verfügbaren Blockraums (data-model.md) in src/cmd_partitionscout/partition_table.py
- [X] T024 [US3] Farben/Bezeichnungen „Nicht vorhanden“ und „Überlappt“, Legendeneintrag „Nicht vorhanden“, Tooltips mit fehlendem Bereich in src/cmd_partitionscout/partition_layout.py
- [X] T025 [US3] `PartitionBarWidget`: rote Schraffur für MISSING, Überlagerung ab `missing_from_blocks`, OVERLAP-Darstellung; Legende zeichnet rote Schraffur in src/cmd_partitionscout/partition_bar.py
- [X] T026 [US3] `MainWindow`: `available_end_bytes` übergeben; der Fall einer einzelnen `.dhd` (empty_x64sc_) läuft ebenfalls über `build_disk_segments` in src/cmd_partitionscout/main_window.py
- [X] T027 [P] [US3] Tests Segmente für kürzer/länger/fehlt/letzter fehlt mit Partition, Überlagerung, ⚠ in tests/test_partition_layout.py und tests/test_disk_set.py
- [X] T028 [P] [US3] Tests Zeichnen/Legende (11 Einträge)/Tooltip der neuen Arten in tests/test_partition_bar.py
- [X] T029 [US3] Bestehende Tests an das neue Verhalten anpassen: `test_data/drive56.dhd` → 55 Zeilen, empty_x64sc_ verlängert statt abgeschnitten in tests/test_main_window.py, tests/test_partition_table.py, tests/test_partition_layout.py

**Checkpoint**: Fehlbereiche sichtbar.

---

## Phase 6: User Story 4 – Alle Dateien sicher sperren (P2)

**Goal**: Atomare Sperre aller Dateien, Meldung mit Dateiname.

**Independent Test**: `.s02` fremd sperren → Meldung nennt `.s02`, nichts gesperrt, vorherige Datei bleibt offen.

- [X] T030 [US4] `ProjectFileManager.open`: LUN-Dateien suchen, alle sperren, Rollback bei Fehler, `failed_path`, `current_files`; `close` gibt alle frei in src/cmd_partitionscout/project_file.py
- [X] T031 [US4] `MainWindow`: Meldungen mit Dateinamen der LUN-Datei (contracts/multi-disk-view.md); `open_project_file` nutzt `current_files` in src/cmd_partitionscout/main_window.py
- [X] T032 [P] [US4] Tests: alle gesperrt, Freigabe bei Schließen/Ersetzen, Rollback bei fremd gesperrter LUN-Datei, schreibgeschützte Datei wird gesperrt in tests/test_project_file.py
- [X] T033 [P] [US4] Test: Meldung nennt LUN-Datei, vorheriger Zustand bleibt in tests/test_main_window.py

---

## Phase 7: Polish

- [X] T034 Komplette Testsuite ausführen, Fehler beheben
- [X] T035 Manuelle Prüfung nach quickstart.md (offscreen-Skript bzw. Zeitmessung für SC-006 mit `test_data/drive56/`)
- [X] T036 Spec-Status auf „Implemented“ setzen in specs/012-cmd-hd-scsi-luns/spec.md

## Dependencies

- Phase 1 → Phase 2 → US1 → US2 → US3; US4 hängt nur von Phase 2 ab und kann parallel zu US1–US3 laufen.
- T016 vor T025; T023 vor T026.

## Parallel Examples

- Phase 2: T007 und T008 parallel nach T006.
- US2: T020, T021, T022 parallel nach T019.
- US4 (T030–T033) parallel zu US2/US3.

## Implementation Strategy

MVP = Phase 1–3 (alle Datenträger sichtbar). Danach US2 (fachlicher Kern), US3 (Fehlbereiche, inkl. Anpassung der Altfälle), US4 (Sperren), Polish.
