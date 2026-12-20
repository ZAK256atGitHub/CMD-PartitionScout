# Tasks: Partitionen in der grafischen Datenträgerdarstellung

**Input**: Design documents from `/specs/010-partitionen-grafikansicht/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Die Teststrategie in plan.md fordert Tests; das Projekt nutzt durchgängig pytest (offscreen). Testaufgaben sind enthalten.

## Format: `[ID] [P?] [Story] Description`

## Phase 1: Setup

- [X] T001 Bestehende Testsuite als Ausgangsbasis ausführen (`QT_QPA_PLATFORM=offscreen .venv/bin/pytest`) und Ergebnis festhalten

---

## Phase 2: Foundational (blockiert alle Stories)

- [X] T002 `DiskSegment` gemäß data-model.md (`DiskSegment.kind`, `DiskSegment.start_blocks`, `DiskSegment.size_blocks`, `DiskSegment.partition`, `DiskSegment.truncated`, abgeleitet `key`, `size_bytes`) in src/cmd_partitionscout/partition_layout.py anlegen
- [X] T003 `build_segments(partitions, file_size_bytes)` mit Sortierung, Lücken als „free“, Klemmung bei Überlappung, Verwerfen bei Start ≥ Dateiende und Kürzung am Dateiende (Regeln data-model.md DiskSegment) in src/cmd_partitionscout/partition_layout.py implementieren
- [X] T004 `layout_segments(segments, total_blocks, bar_width, min_width=6)` (Water-Filling, kumulative Rundung; Regeln data-model.md SegmentGeometry) in src/cmd_partitionscout/partition_layout.py implementieren
- [X] T005 [P] Tests für `build_segments` und `layout_segments` (drive56-Werte, empty_x64sc-Werte, Lücken, Überlappung, Start hinter Ende, Mindestbreite, zu schmale Breite, Σ Breite = Balkenbreite) in tests/test_partition_layout.py

**Checkpoint**: Abschnitte und Pixelgeometrie sind ohne Qt getestet.

---

## Phase 3: User Story 1 – Partitionen maßstabsgetreu im Balken (P1) 🎯 MVP

**Goal**: Farbige, beschriftete Partitionsblöcke im grauen Platzhalter, Legende, Marker obenauf.

**Independent Test**: drive56.dhd öffnen → Blöcke SYSTEM und NATIVE#01 proportional, Marker sichtbar, Legende mit 10 Einträgen.

- [X] T006 [US1] Farbtabelle (`PARTITION_TYPE_COLORS`, `UNKNOWN_TYPE_COLOR`, `FREE_COLOR`, `LEGEND_ENTRIES`, research.md R4), `segment_color` und `segment_label_lines` in src/cmd_partitionscout/partition_layout.py
- [X] T007 [US1] `PartitionBarWidget` mit `set_segments`, `segment_geometries`, `segment_at`, `paintEvent` (Füllung, Rahmen, Schraffur für frei, elidierter dreizeiliger Text, Clipping) und Größenhinweisen 0 Breite in src/cmd_partitionscout/partition_bar.py
- [X] T008 [US1] `PartitionLegendWidget` (10 Einträge, nicht interaktiv, `entries()`) in src/cmd_partitionscout/partition_bar.py
- [X] T009 [US1] `DiskPlaceholderWidget`: `partition_slots` durch `PartitionBarWidget` ersetzen, Segmente aus `VirtualDisk.partition_table_result` (nur Status `success`) und Dateigröße setzen, Marker bleibt oben; `PLACEHOLDER_HEIGHT` auf 72 in src/cmd_partitionscout/disk_view.py
- [X] T010 [US1] Legende unter `disk_view` in src/cmd_partitionscout/main_window.py einfügen; sichtbar nur bei erfolgreicher Partitionstabelle, beim Schließen ausblenden
- [X] T011 [P] [US1] Widget-Tests: Blockanzahl, Geometrie nach Resize, Farben, Beschriftung, Marker über Balken, Legende 10 Einträge in tests/test_partition_bar.py
- [X] T012 [US1] Bestehenden Test `test_placeholder_has_empty_partition_slot_container` an den neuen Balken anpassen und Integrationstest Öffnen/Schließen/Ersetzen für Balken und Legende in tests/test_main_window.py

**Checkpoint**: MVP – Partitionen sichtbar.

---

## Phase 4: User Story 2 – Nicht zugeordnete Bereiche und Problemfälle (P1)

**Goal**: „Nicht zugeordnet“-Blöcke, Warnkennzeichnung abgeschnittener Partitionen, unveränderter Platzhalter ohne Tabelle.

**Independent Test**: empty_x64sc_.dhd öffnen → vorderer freier Block, Partition 3 mit ⚠ und roter Umrandung am rechten Rand.

- [X] T013 [US2] Warnpräfix „⚠ “ in `segment_label_lines` für `DiskSegment.truncated` (data-model.md) in src/cmd_partitionscout/partition_layout.py
- [X] T014 [US2] Rote, gestrichelte 2-px-Umrandung für gekürzte Partitionen in `PartitionBarWidget.paintEvent` in src/cmd_partitionscout/partition_bar.py
- [X] T015 [P] [US2] Tests: Freiblöcke mit Beschriftung/Größe, Warnung bei Partition 3 von empty_x64sc_.dhd, kein Balkeninhalt bei beschädigter Tabelle in tests/test_partition_bar.py und tests/test_main_window.py

---

## Phase 5: User Story 3 – Verknüpfte Auswahl (P2)

**Goal**: Einfachauswahl synchron zwischen Grafik und Tabelle, Esc hebt auf.

**Independent Test**: Block NATIVE#01 anklicken → Zeile 1 markiert; Zeile 0 anklicken → Systemblock markiert; Esc → nichts markiert.

- [X] T016 [US3] `PartitionBarWidget`: `segment_clicked`-Signal, `mousePressEvent`, `set_selected_key`, Hervorhebung (3-px-Rahmen in Highlight-Farbe) in src/cmd_partitionscout/partition_bar.py
- [X] T017 [US3] `DiskView`: `selected_key` (data-model.md Selection), `select_key`, `clear_selection`, Signal `selection_changed`, Zurücksetzen in `set_disks`/`clear`/`remove_disk` in src/cmd_partitionscout/disk_view.py
- [X] T018 [US3] `PartitionTableView`: `SingleSelection`/`SelectRows`, `select_partition_id`, `selected_partition_id`, Signal `partition_selected`; Sortierung/Kontextmenü/Bearbeitung weiterhin aus in src/cmd_partitionscout/partition_table_view.py
- [X] T019 [US3] `MainWindow`: Synchronisation mit `_syncing`-Flag, Esc-`QShortcut` (WindowShortcut) in src/cmd_partitionscout/main_window.py
- [X] T020 [US3] `test_partition_table_is_display_only` an SingleSelection anpassen; Tests für Grafik→Tabelle, Tabelle→Grafik, Freiblock hebt Tabellenauswahl auf, Esc, Schließen/Ersetzen setzt Auswahl zurück in tests/test_main_window.py
- [X] T021 [P] [US3] Tests für `select_partition_id`/`partition_selected` in tests/test_partition_table_view.py

---

## Phase 6: User Story 4 – Tooltip (P3)

**Goal**: Detail-Tooltip für jeden Block.

**Independent Test**: Tooltiptext des Systemblocks enthält Start 384 Blöcke und Größe 144 Blöcke (72 KB).

- [X] T022 [US4] `segment_tooltip` gemäß contracts/partition-bar.md in src/cmd_partitionscout/partition_layout.py
- [X] T023 [US4] Tooltip-Ereignis (`QEvent.ToolTip`) in `PartitionBarWidget.event` in src/cmd_partitionscout/partition_bar.py
- [X] T024 [P] [US4] Tests für Tooltiptexte (Partition, frei, gekürzt) in tests/test_partition_layout.py

---

## Phase 7: Polish

- [X] T025 Gesamte Testsuite offscreen ausführen, Regressionen beheben (Fenstergröße, Marker, Tabelle)
- [X] T026 Manuelle Prüfung gemäß quickstart.md (Screenshot offscreen) durchführen
- [X] T028 [US1] Marker blockrelativ positionieren: `marker_pixel_in_segments` in src/cmd_partitionscout/partition_layout.py, `PartitionBarWidget.marker_pixel` in src/cmd_partitionscout/partition_bar.py, Nutzung in `DiskPlaceholderWidget._update_children` in src/cmd_partitionscout/disk_view.py (Spec FR-008)
- [X] T029 [P] [US1] Tests: Marker im Systemblock für drive56 und empty_x64sc_ bei mehreren Breiten, Fallback ohne Partitionen in tests/test_partition_layout.py, tests/test_partition_bar.py und tests/test_main_window.py
- [X] T027 Spec-Status auf „Implemented“ setzen in specs/010-partitionen-grafikansicht/spec.md

---

## Dependencies & Execution Order

- Phase 2 → alle Stories. US1 → US2 (nutzt Balken), US1 → US3 (Balken + Hervorhebung), US1 → US4 (Balken-Ereignis).
- US2, US3, US4 sind nach US1 voneinander unabhängig.

## Parallel Opportunities

- T005 parallel zu T003/T004-Nacharbeit (eigene Datei).
- T011, T015, T021, T024 jeweils parallel zur Implementierung in anderen Dateien.
- Nach US1: US2, US3, US4 parallel bearbeitbar.

## Implementation Strategy

MVP = Phase 1–3 (Partitionen sichtbar inkl. Legende). Danach US2 (Korrektheit der Darstellung), US3 (Auswahl), US4 (Tooltip), jeweils mit eigenem Testlauf.
