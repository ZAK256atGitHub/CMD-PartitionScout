---

description: "Task list for feature 020"
---

# Tasks: Grafikbereich im Stil der Windows-Datenträgerverwaltung

**Input**: Design documents from `/specs/020-grafik-windows-stil/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/graphic-style.md, quickstart.md

**Tests**: Ja. Wie in den bisherigen Features werden automatische Tests (pytest, Qt offscreen) mitgeführt.

**Analyse-Log (Spec 017)**: geprüft, nicht betroffen (spec.md FR-019, plan.md Constitution Check). Es gibt keine Aufgabe für `analysis_log.py`. T019 prüft nur, dass `tests/test_analysis_log.py` weiter besteht.

## Format: `[ID] [P?] [Story] Description`

## Phase 1: Setup

Keine Aufgaben, die bestehende Struktur reicht.

## Phase 2: Foundational (Qt-freie Darstellungsgrößen)

- [X] T001 Konstanten `STRIP_HEIGHT`, `BLOCK_GAP`, `PARTITION_BODY_COLOR`, `FREE_STRIP_COLOR`, `UNSTORED_STRIP_COLOR`, `UNUSED_STRIP_COLOR`, `MISSING_STRIP_COLOR`, `LEGEND_STRIP_COLORS` und die Funktion `segment_strip_color(segment)` nach data-model.md (Leistenfarbe) in src/cmd_partitionscout/partition_layout.py ergänzen
- [X] T002 Funktion `block_geometries(slots, gap, min_width)` nach data-model.md (Gezeichneter Block, Regel und Invarianten) in src/cmd_partitionscout/partition_layout.py ergänzen
- [X] T003 [P] Tests für `block_geometries` (Fuge zwischen Blöcken, letzter Block ungekürzt, keine Fuge unter Mindestbreite, keine Überlappung) und `segment_strip_color` in tests/test_partition_layout.py

**Checkpoint**: Rechenlogik ist getestet, noch ohne sichtbare Änderung.

## Phase 3: User Story 1 – Vertrautes Erscheinungsbild der Datenträgerzeilen (P1) 🎯 MVP

**Goal**: Weiße Zeilen ohne Abstand, Trennlinie, graues Infofeld mit Laufwerkssymbol, immer hell.

**Independent Test**: `drive56.dhd` öffnen, Zeilenbild gemäß quickstart.md Schritt 1 und 3 prüfen.

- [X] T004 [US1] `rows_container` in src/cmd_partitionscout/disk_view.py: helle Palette (Window weiß, WindowText/Text schwarz), `autoFillBackground`, Layoutränder und Abstand 0
- [X] T005 [US1] `DriveIconWidget` (18 × 14 px, selbst gezeichnete Festplatte, kein QLabel) in src/cmd_partitionscout/disk_view.py anlegen und im Infofeld per `QHBoxLayout` vor den Titel setzen; Titel bleibt direktes Kind des Infofelds
- [X] T006 [US1] `DiskInformationFrame` in src/cmd_partitionscout/disk_view.py: grauer Hintergrund `INFORMATION_BACKGROUND` per begrenztem Stylesheet, ohne Box-Rahmen; markiert zusätzlich `border: 2px solid palette(highlight)`
- [X] T007 [US1] `DiskRowWidget` in src/cmd_partitionscout/disk_view.py: Ränder (links 0, sonst 6 px um den Balken), Trennlinie `ROW_SEPARATOR_COLOR` unten in `paintEvent`, Infofeld über volle Zeilenhöhe
- [X] T008 [US1] Tests in tests/test_disk_view.py: weißer Zeilenhintergrund und Palette, Zeilen ohne Abstand, Trennlinie, Symbol vorhanden vor dem Titel, Infofeld grau, Markierungsrahmen

**Checkpoint**: Zeilenbild steht, Balken noch im alten Blockstil.

## Phase 4: User Story 2 – Partitionsblöcke mit Farbleiste (P1)

**Goal**: Leiste in Typfarbe, weißer Körper, Fugen, Marker/Warnung/Teilüberlagerung wie bisher.

**Independent Test**: `empty_x64sc_.dhd` öffnen, quickstart.md Schritt 4 prüfen.

- [X] T009 [US2] `PartitionBarWidget` in src/cmd_partitionscout/partition_bar.py: Slots mit `min_width = MIN_BLOCK_WIDTH + BLOCK_GAP`, `block_geometries()` ergänzen; `segment_rect`, `segment_at` (Fuge → `None`), Tooltip und `marker_pixel` auf gezeichnete Blöcke umstellen
- [X] T010 [US2] `_paint_segment` in src/cmd_partitionscout/partition_bar.py: Leiste `segment_strip_color`, Partitionskörper `PARTITION_BODY_COLOR`, Teilüberlagerungen nur im Körper, Rahmen, Warnrahmen und Auswahl über den ganzen Block, Text im Körper
- [X] T011 [US2] `DiskPlaceholderWidget` in src/cmd_partitionscout/disk_view.py: mit Segmenten weiß und rahmenlos, ohne Segmente grau mit Rahmen wie bisher; `PLACEHOLDER_HEIGHT = 80`
- [X] T012 [US2] Tests in tests/test_partition_bar.py: Typfarbe in der Leiste, Weiß im Körper (ersetzt die alte Füllfarbenprüfung), Fuge in Zeilenfarbe, Klick auf Fuge ohne Wirkung und ohne Tooltip, Teilüberlagerung nicht in der Leiste, Marker nie in einer Fuge

**Checkpoint**: Neuer Blockstil für Partitionen.

## Phase 5: User Story 3 – Sonderbereiche im neuen Stil (P2)

**Goal**: Leisten Schwarz, Dunkelgrau, Rot; Körper mit heutiger Schraffur.

**Independent Test**: quickstart.md Schritt 1 (Bereich vor SYSTEM, Datenträger 1) und Schritt 4 („Nicht gespeichert“).

- [X] T013 [US3] In src/cmd_partitionscout/partition_bar.py Sonderbereiche mit Leiste und Körper zeichnen (Füllfarbe und Schraffur nur im Körper)
- [X] T014 [US3] Tests in tests/test_partition_bar.py: Leistenfarbe je Sonderbereich, Schraffur weiterhin im Körper

## Phase 6: User Story 4 – Auswahl, Tooltips und Legende (P2)

**Goal**: Bestehende Bedienung unverändert, Legende im neuen Stil.

**Independent Test**: quickstart.md Schritt 2, 3 und 5.

- [X] T015 [US4] `PartitionLegendWidget.paintEvent` in src/cmd_partitionscout/partition_bar.py: Sonderbereichs-Kästchen mit 4-px-Streifen in `LEGEND_STRIP_COLORS`, darunter Füllung und Schraffur; Partitionstypen voll in Typfarbe
- [X] T016 [US4] Test der Legenden-Kästchen in tests/test_partition_bar.py
- [X] T017 [US4] Bestehende Auswahl-, Tooltip-, Marker- und Hauptfenstertests in tests/test_partition_bar.py und tests/test_main_window.py laufen lassen; nur Farb- oder Maßannahmen anpassen, kein Verhalten

## Phase 7: Polish

- [X] T018 Gesamte Testsuite `.venv/bin/python -m pytest -q`
- [X] T019 `tests/test_analysis_log.py` besteht unverändert (FR-019)
- [X] T020 Offscreen-Screenshots von `drive56.dhd` und `empty_x64sc_.dhd` erstellen und gegen quickstart.md prüfen
- [X] T021 Status in specs/020-grafik-windows-stil/spec.md auf „Implemented“ setzen

## Phase 8: Nachtrag – „Nicht gespeichert“ eindeutig ohne Partition (FR-020)

- [X] T022 [US3] Mittlere Beschriftungszeile `UNSTORED_UNASSIGNED_LINE`, Tooltip-Zeile `UNSTORED_UNASSIGNED_NOTE` und ergänzte Legendenbeschreibung in src/cmd_partitionscout/partition_layout.py
- [X] T023 [US3] Tests für Beschriftung, Tooltip und Legenden-Tooltip in tests/test_partition_layout.py anpassen
- [X] T024 Gesamte Testsuite `.venv/bin/python -m pytest -q`

## Dependencies & Execution Order

- Phase 2 → alle Stories. US1 hängt nur von Phase 2 ab (eigentlich unabhängig). US2 braucht T001/T002. US3 baut auf T010 auf (gleiche Zeichenfunktion). US4 braucht US2/US3 für die Prüfung.
- Gleiche Datei `partition_bar.py` in T009, T010, T013, T015 → nacheinander.

## Parallel Example

- T003 parallel zu T004–T007 (andere Dateien).
- T008 (tests/test_disk_view.py) parallel zu T009/T010 (partition_bar.py).

## Implementation Strategy

MVP = Phase 2 + US1 + US2 (Zeilen und Blockstil). Danach US3 und US4, zuletzt Polish.
