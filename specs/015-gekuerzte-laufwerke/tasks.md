---

description: "Task list for feature 015"
---

# Tasks: Gekürzt eingetragene Laufwerke („Nicht genutzt“)

**Input**: Design documents from `/specs/015-gekuerzte-laufwerke/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/disk-set.md

**Tests**: Ja – die Spec verlangt automatische Tests mit synthetischen Sets (Assumptions).

## Format: `[ID] [P?] [Story] Description`

## Phase 1: Setup

Keine Aufgaben: bestehende Struktur und Fixtures (`tests/lun_fixtures.py`, `DriveMap(...)` direkt) reichen.

## Phase 2: Foundational

- [X] T001 `OVERLAP_KIND`/`OVERLAP_LABEL`/`OVERLAP_COLOR`/`is_overlap` durch `UNUSED_KIND`, `UNUSED_LABEL = "Nicht genutzt"`, `UNUSED_COLOR`, `UNUSED_HATCH_COLOR`, `UNUSED_EXPLANATION`, `is_unused` und `is_compressible` ersetzen (data-model.md `DiskSegment.kind`, `DiskSegment.is_unused`, `DiskSegment.is_compressible`; research.md R1) in src/cmd_partitionscout/partition_layout.py
- [X] T002 `DiskNote.warning: bool = True` ergänzen (data-model.md `DiskNote.warning`) in src/cmd_partitionscout/disk_set.py

## Phase 3: User Story 1 – Gekürztes Laufwerk neutral darstellen (P1) 🎯 MVP

**Goal**: Überstehender Dateiteil als „Nicht genutzt“ (grau, Kreuzschraffur), neutraler Hinweis statt „überlappt nächsten Datenträger“.

**Independent Test**: Datei 0 mit 100 Blöcken, Eintrag 1 bei 60 → `[(FREE, 0, 60), (UNUSED, 60, 40)]`, Hinweis `SHORTENED` „gekürzt eingetragen (40 Blöcke ungenutzt)“ mit `warning=False`.

### Tests

- [X] T003 [P] [US1] Tests anpassen/ergänzen: `test_overlapping_file_gets_overlap_segment` → `UNUSED_KIND`; `test_shorter_and_longer_files_than_their_area` und `test_one_block_overlap_is_still_reported` → `SHORTENED` mit „(20 Blöcke ungenutzt)“ bzw. „(1 Block ungenutzt)“ und `warning is False`; neuer Test für den letzten Datenträger mit Endmarke vor dem Dateiende ohne Partition (kein ⚠-Hinweis); Test für Bereich der Länge 0 (zwei Einträge mit gleichem Start → ganze Datei „Nicht genutzt“, keine negative Länge, keine Stauchung) in tests/test_disk_set.py
- [X] T004 [P] [US1] Tests für `segment_color`, `segment_label_lines` („Nicht genutzt“) und `segment_tooltip` (Erklärung, Start, Größe) eines `unused`-Abschnitts sowie Legendeneintrag „Nicht genutzt“ nach „Nicht gespeichert“ in tests/test_partition_layout.py
- [X] T005 [P] [US1] Test: `unused`-Abschnitt wird mit Kreuzschraffur gezeichnet (Pixelprobe ≠ Farbe von „Nicht gespeichert“) und ist einzeln auswählbar in tests/test_partition_bar.py
- [X] T006 [P] [US1] Test: neutraler Hinweis erscheint ohne „⚠“ in grauer Schrift, Warnhinweise weiterhin mit „⚠“ in tests/test_disk_view.py

### Implementation

- [X] T007 [US1] `segment_color`, `segment_label_lines`, `segment_tooltip` und `LEGEND_ENTRIES` auf „Nicht genutzt“ umstellen (contracts/disk-set.md, Abschnitt `partition_layout`) in src/cmd_partitionscout/partition_layout.py
- [X] T008 [US1] `build_disk_layouts`: `OVERLAPS_NEXT` durch `SHORTENED` (Kurztext mit Singular bei N = 1, Detailtext laut research.md R3, `warning=False`) ersetzen; `build_disk_segments.add_gap`: `UNUSED_KIND` statt `OVERLAP_KIND` in src/cmd_partitionscout/disk_set.py
- [X] T009 [US1] `_paint_unused_hatch` (`DiagCrossPattern`, `UNUSED_HATCH_COLOR`) für `unused`-Abschnitte und in `LEGEND_HATCHES` in src/cmd_partitionscout/partition_bar.py
- [X] T010 [US1] Hinweise nach `DiskNote.warning` (data-model.md `DiskNote.warning`) darstellen: mit → „⚠ kurz“ `#b00000`, ohne → „kurz“ `#707070` in src/cmd_partitionscout/disk_view.py (ggf. Weitergabe in src/cmd_partitionscout/main_window.py prüfen)

**Checkpoint**: US1 vollständig und testbar.

## Phase 4: User Story 2 – Partition hinter der Endmarke weiter warnen (P1)

**Goal**: Partitionsteile des letzten Datenträgers hinter dem Bereichsende, aber in der Datei, werden kreuzschraffiert überlagert und mit „⚠“ gekennzeichnet.

**Independent Test**: Datei 100 Blöcke, Endmarke 60, Partition 50–80 → Partitionsteil 50–80 mit `unused_from_blocks == 60`, `unused_blocks == 20`, `truncated`; Tooltip enthält „⚠ Liegt hinter dem Ende laut Laufwerkstabelle“.

### Tests

- [X] T011 [P] [US2] Tests für `unused_from_blocks`/`unused_blocks`/`truncated` (inkl. Partition, die zusätzlich über das Dateiende reicht: Kreuzschraffur bis Dateiende, danach rot) in tests/test_disk_set.py
- [X] T012 [P] [US2] Tooltip-Test für Partitionsteile mit `unused_blocks > 0` (Zeile „Nicht genutzt ab Block …“ und `BEHIND_TABLE_END_NOTE`; `TRUNCATED_NOTE` nur bei Teil hinter dem Dateiende) in tests/test_partition_layout.py
- [X] T013 [P] [US2] Zeichentest: Kreuzschraffur-Überlagerung ab proportionaler Position in tests/test_partition_bar.py

### Implementation

- [X] T014 [US2] `DiskSegment.unused_from_blocks` und `unused_blocks` (data-model.md `DiskSegment.unused_from_blocks`, `DiskSegment.unused_blocks`), `BEHIND_TABLE_END_NOTE` und Tooltip-Erweiterung in src/cmd_partitionscout/partition_layout.py
- [X] T015 [US2] `build_disk_segments`: `unused_from` je Partitionsteil berechnen und `truncated` erweitern (research.md R4) in src/cmd_partitionscout/disk_set.py
- [X] T016 [US2] Überlagerung der Partitionsteile mit `_paint_unused_hatch` von `unused_from_blocks` bis zum Beginn der grauen/roten Überlagerung in src/cmd_partitionscout/partition_bar.py

**Checkpoint**: US1 und US2 funktionieren.

## Phase 5: User Story 3 – Große ungenutzte Bereiche stauchen (P2)

**Goal**: „Nicht genutzt“ und „Nicht gespeichert“ werden gemeinsam auf 25 % gestaucht.

**Independent Test**: Datei 10000, Bereich 1000 → `unused`-Abschnitt `compressed`, Gewicht = 1000/3, Beschriftung „≈ Nicht genutzt“, Tooltip „verkürzt dargestellt“.

- [X] T017 [P] [US3] Tests für `compress_unstored` mit `unused`-Abschnitten (allein, gemischt, nur `unused` → keine Stauchung) und für „≈ Nicht genutzt“ in tests/test_partition_layout.py
- [X] T018 [P] [US3] Test über `build_disk_segments` (Datei 10000, Bereich 1000) in tests/test_disk_set.py
- [X] T019 [US3] `compress_unstored` auf `is_compressible` umstellen; „≈“ und „verkürzt dargestellt“ für `unused` in src/cmd_partitionscout/partition_layout.py

## Phase 6: Polish & Cross-Cutting

- [X] T020 Verbliebene Verweise auf „Überlappt“/`OVERLAP`/`OVERLAPS_NEXT` in src/ und tests/ entfernen (`grep`)
- [X] T021 Gesamte Testsuite `.venv/bin/python -m pytest -q` grün
- [X] T022 Manuelle Prüfung laut quickstart.md (drive56, empty_x64sc_ unverändert; Legende) in specs/015-gekuerzte-laufwerke/quickstart.md
- [X] T023 Status der Spec auf „Implemented“ setzen in specs/015-gekuerzte-laufwerke/spec.md

## Dependencies & Execution Order

- Phase 2 (T001, T002) blockiert alle Stories.
- US1 (T003–T010) vor US2 (nutzt `_paint_unused_hatch`, `UNUSED_*`) und US3 (nutzt `unused`-Abschnitte).
- US2 und US3 sind voneinander unabhängig.
- Innerhalb einer Story: Tests zuerst (sollen fehlschlagen), dann Implementierung.

## Parallel Example: User Story 1

```text
T003 tests/test_disk_set.py
T004 tests/test_partition_layout.py
T005 tests/test_partition_bar.py
T006 tests/test_disk_view.py
```

## Implementation Strategy

1. Phase 2, dann US1 → MVP: kein falscher Überlappungsfehler mehr.
2. US2 → Widerspruch Partition/Endmarke bleibt sichtbar.
3. US3 → Lesbarkeit bei großen Überständen.
4. Polish.
