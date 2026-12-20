---

description: "Task list for feature 013"
---

# Tasks: Ende der Laufwerkstabelle und „Nicht gespeichert“-Bereiche

**Input**: Design documents from `/specs/013-tabellenende-nicht-gespeichert/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/disk-set.md

**Tests**: Ja – die Spec verlangt automatische Tests mit synthetischen Sets (Assumptions).

## Format: `[ID] [P?] [Story] Description`

## Phase 1: Setup

- [X] T001 Fixture erweitern: `build_dhd(..., table_end: int | None = None, end_marker: bool = True)` schreibt hinter den Einträgen eine `$FF`-Endmarke mit Startadresse `table_end` (Standard wie bisher 0); `end_marker=False` füllt die Slots 0–55 ohne `$FF` (mit gültigen Dummy-Einträgen bzw. ungültigen IDs ≠ $FF) in tests/lun_fixtures.py

## Phase 2: Foundational

- [X] T002 `DriveMap` einführen (data-model.md `DriveMap.entries`, `DriveMap.end_block`, `DriveMap.has_end_marker`) und `read_drive_map` auf Slots 0–55 (Geräte 0–54) mit Stopp beim ersten `$FF` umstellen, inklusive Verwerfen eines unbrauchbaren Endes (research.md R1/R2) in src/cmd_partitionscout/disk_set.py
- [X] T003 `build_disk_layouts` nimmt `DriveMap | Sequence[DriveMapEntry] | None` an (contracts/disk-set.md) in src/cmd_partitionscout/disk_set.py

## Phase 3: User Story 1 – Ende der Laufwerkstabelle (P1) 🎯 MVP

**Goal**: Letzter Eintrag bekommt seinen Bereich bis zum Tabellenende; angehängte Dateien beginnen frühestens dort; Hinweis bei fehlender Endmarke.

**Independent Test**: `test_data/drive56.dhd` → 55 Zeilen, letzte „Datei fehlt“ mit 112640 Blöcken.

- [X] T004 [P] [US1] Tests für `read_drive_map`: Stopp beim ersten `$FF`, Tabellenende, spätere Slots ignoriert, keine Endmarke, unbrauchbares Ende, echte Daten (`drive56.dhd` Ende 3160064, `empty_x64sc_.dhd` Ende 8388607 mit 1 Eintrag); bestehende Tests auf `DriveMap.entries` anpassen in tests/test_disk_set.py
- [X] T005 [P] [US1] Tests für Layouts: letzter Eintrag mit Bereich bis Tabellenende, fehlende letzte Datei „Datei fehlt“ mit Länge bis Ende, angehängte Datei startet am Tabellenende, Partition über Tabellenende verlängert `is_last`-Datenträger, Hinweis `NO_END_MARKER` auf Datenträger 0, 012-Verhalten ohne Ende unverändert, `test_data/drive56.dhd` allein (SC-001) und `drive56/`-Set (SC-002, s67 Start 3160064) in tests/test_disk_set.py
- [X] T006 [US1] Bereichsende mit Tabellenende, Startcursor für unverzeichnete Dateien, `DiskLayout.is_last` (data-model.md `DiskLayout.is_last`, `DiskLayout.owned_end_block`), Verlängerung durch Partitionen für `is_last` und Hinweis `NO_END_MARKER` (data-model.md `DiskLayout.notes`; Kurztext „Laufwerkstabelle ohne Endmarke“) in src/cmd_partitionscout/disk_set.py
- [X] T007 [US1] `split_partitions`: obere Grenze `None` für `is_last`, sonst `owned_end_block`; `build_disk_segments`: Partitionen bei `is_last` bis `display_blocks` begrenzen, Teil jenseits des Bereichs rot in src/cmd_partitionscout/disk_set.py

## Phase 4: User Story 2 – „Nicht gespeichert“ (P1)

**Goal**: Grau schraffierte, auswählbare „Nicht gespeichert“-Abschnitte mit Überlagerung, Legende und Verkürzung auf 25 %.

**Independent Test**: `test_data/empty_x64sc_.dhd` → „≈ Nicht gespeichert“ mit 25 % Breite, Partition 3 grau überlagert mit „⚠“.

- [X] T008 [P] [US2] Tests für Zonen: Datei kürzer (≥ 2 Blöcke) → `unstored`, fehlende Datei → `missing`, Partition mit grauem und rotem Teil (`unstored_from_blocks`, `missing_from_blocks`), Überlappung unverändert; bestehende Tests aus 012 an „Nicht gespeichert“ anpassen in tests/test_disk_set.py
- [X] T009 [P] [US2] Tests für Verkürzung und Gewichte: N > R/3 → genau 25 %, N ≤ R/3 unverändert, nur `unstored` → keine Verkürzung, `segments_display_blocks`, `layout_segments` nach Gewicht, Beschriftung „≈ Nicht gespeichert“, Tooltip mit echter Größe und „verkürzt dargestellt“, Legende enthält „Nicht gespeichert“ in tests/test_partition_layout.py
- [X] T010 [P] [US2] Tests für Balken: `unstored`-Abschnitt auswählbar ohne Tabellenzeile, Tooltip, Breite ≈ 25 % ±1 px in tests/test_partition_bar.py
- [X] T011 [US2] `UNSTORED_KIND`, Label, Farben, Legendeneintrag, `DiskSegment.unstored_from_blocks`, `DiskSegment.display_blocks` (data-model.md `DiskSegment.kind`, `DiskSegment.unstored_from_blocks`, `DiskSegment.missing_from_blocks`, `DiskSegment.display_blocks`), Eigenschaften `is_unstored`/`compressed`/`weight`/`unstored_blocks`, `layout_segments` nach Gewicht, Farbe/Beschriftung/Tooltip in src/cmd_partitionscout/partition_layout.py
- [X] T012 [US2] `build_disk_segments` auf Zonen umstellen (research.md R4), Verkürzung anwenden (R6), `segments_display_blocks` ergänzen in src/cmd_partitionscout/disk_set.py
- [X] T013 [US2] Graue `FDiagPattern`-Schraffur für `unstored`-Abschnitte und grauen Überlagerungsteil, rote Überlagerung ab `missing_from_blocks`; Legende wählt Schraffur nach Bezeichnung in src/cmd_partitionscout/partition_bar.py
- [X] T014 [US2] Abschnitte immer aufbauen, `display_size_bytes = segments_display_blocks(...) · 512`, Abschnitte nur bei gültiger Partitionstabelle an die Ansicht (research.md R7) in src/cmd_partitionscout/main_window.py
- [X] T015 [US2] Integrationstest `empty_x64sc_.dhd` (SC-003): 1 Zeile, Bereich bis 8388607, „Nicht gespeichert“ verkürzt, Partition 3 mit ⚠ und grauer Überlagerung, Legende; zusätzlich Zeilenbreiten nach verkürzter Länge in tests/test_main_window.py

## Phase 5: User Story 3 – 1-Block-Lücke (P2)

**Goal**: Genau 1 Block kürzer als der Bereich → kein Block, kein Hinweis.

**Independent Test**: Synthetisches Set mit Abständen „Datei + 1“ zeigt keinen Zusatzblock.

- [X] T016 [P] [US3] Tests: Lücke 1 Block (nächster Start und Tabellenende) toleriert, 2 Blöcke → „Nicht gespeichert“, +1 Block Überlappung weiterhin markiert, Partition im Lückenblock normal behandelt in tests/test_disk_set.py
- [X] T017 [US3] `DiskLayout.gap_tolerated` (data-model.md `DiskLayout.gap_tolerated`, `DiskLayout.display_blocks`) setzen und in Länge und Zonen berücksichtigen in src/cmd_partitionscout/disk_set.py

## Phase 6: Polish

- [X] T018 Volle Testsuite `.venv/bin/python -m pytest -q` ausführen und Fehler beheben
- [X] T019 Manuelle Prüfung laut quickstart.md (offscreen-Screenshots der drei Testdateien) und prüfen, dass kein Text die 55-Geräte-Grenze nennt (FR-017)
- [X] T020 Spec-Status auf „Implemented“ setzen in specs/013-tabellenende-nicht-gespeichert/spec.md

## Dependencies & Execution Order

- T001 → T002 → T003 → US1 (T004–T007) → US2 (T008–T015) → US3 (T016–T017) → Polish.
- US2 setzt das Bereichsende aus US1 voraus; US3 setzt die Zonen aus US2 voraus.
- Innerhalb einer Phase können die [P]-Testaufgaben parallel geschrieben werden; T006/T007/T012/T017 betreffen dieselbe Datei und laufen nacheinander.

## Parallel Example: User Story 2

```text
T008 tests/test_disk_set.py  |  T009 tests/test_partition_layout.py  |  T010 tests/test_partition_bar.py
```

## Implementation Strategy

MVP = Phase 1–3 (Tabellenende); danach US2 als eigentlicher Sichtgewinn, US3 als Feinschliff. Nach jeder Phase die Testsuite laufen lassen.
