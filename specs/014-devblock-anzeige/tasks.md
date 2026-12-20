---

description: "Task list for feature 014"
---

# Tasks: DevBlock-Anzeige

**Input**: Design documents from `/specs/014-devblock-anzeige/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/dev-block.md, contracts/dev-block-view.md

**Tests**: Ja – SC-003 verlangt einen automatischen Abdeckungstest; wie bei 012/013 werden Modell, View und Hauptfenster mit pytest geprüft (Qt offscreen).

## Format: `[ID] [P?] [Story] Description`

## Phase 1: Setup

- [X] T001 Fixture erweitern: `build_dhd(..., config: dict[int, bytes] | None = None, raw_slots: Sequence[tuple[int, int]] | None = None)`. `config` überschreibt Bytes ab einem Offset im Bereich $0400–$05FF (nach allen übrigen Schreibvorgängen). `raw_slots` schreibt (Rohbyte, Start) in die Slots 0…n-1 ohne automatische Endmarke und ersetzt `drive_map`/`end_marker` in tests/lun_fixtures.py

## Phase 2: Foundational

- [X] T002 Modul anlegen mit Konstanten (`CONFIG_BLOCK_OFFSET`, `CONFIG_BLOCK_SIZE`, `SLOT_COUNT`), den frozen Dataclasses `DevBlockField`, `OsEntry`, `DriveSlot`, `DevBlock`, `DriveRow` (data-model.md `DevBlockField.byte_offsets`, `DevBlockField.state`, `DriveSlot.status`, `DriveSlot.end_block`, `DriveSlot.duplicate_of`, `DevBlock.raw`, `DevBlock.table_end_block`, `DriveRow.slot`, `DriveRow.disk_index`, `DriveRow.severity`) und `read_config_block` laut contracts/dev-block.md in src/cmd_partitionscout/dev_block.py

## Phase 3: User Story 1 – Alle Felder des Konfigurationsblocks (P1) 🎯 MVP

**Goal**: Der Tab „DevBlock“ zeigt alle dekodierten Felder (System-Header, Zusammenfassung der Laufwerkstabelle, Geräteparameter, Signatur) und einen Hinweis ohne Signatur.

**Independent Test**: `test_data/drive56.dhd` öffnen → Feldbaum zeigt HD-DOS 1.92 / 03/22/96, GEOS-OS 2.00, Geräteadresse 10, Standardpartition 1, Signatur „gültig“, Endmarke Slot 55, Tabellenende 3160064.

- [X] T003 [P] [US1] Tests für `read_config_block` (Erfolg, Datei zu kurz, negativer Start, fehlende Datei) und `parse_dev_block`: OS-Einträge (data-model.md `OsEntry.empty`, Titel, Version ohne führende Leerzeichen, Lage „Sektor $000E (Byte $0E00)“), Geräteparameter ($05E4 $88/$89 → Swap, $05E5 $80 → „ID 7“, $05E6–$05E7 Lage), reserviert ≠ 0 → `reserved_nonzero`, Signatur gültig/ungültig, `ValueError` bei falscher Länge, Abdeckungstest (SC-003: Felder + Slot-Bytes = $0400–$05FF ohne Überschneidung, Signatur-Zusammenfassung ausgenommen), Zusammenfassungsfelder (data-model.md `DevBlock.summary_fields`), echte Daten `drive56.dhd`/`empty_x64sc_.dhd` (skip wenn fehlend) in tests/test_dev_block.py
- [X] T004 [US1] `parse_dev_block` implementieren: Feldkatalog (research.md R3), OS-Einträge n=0–3, Geräteparameter und Signatur laut Tabelle in contracts/dev-block.md, Slot-Dekodierung mit Statusregeln (data-model.md `DriveSlot.status`, `DriveSlot.end_block`, research.md R4/R5), `end_marker_slot`, `table_end_block`, Zähler und `summary_fields()` in src/cmd_partitionscout/dev_block.py
- [X] T005 [P] [US1] View-Tests Teil 1: `set_dev_block` füllt `field_tree` mit den vier Wurzelgruppen und Spalten Feld/Offset/Roh/Wert, leere OS-Einträge zugeklappt mit „leer“, Farben für `unknown`/`reserved_nonzero`/`error`; `show_missing` zeigt „Kein CMD-HD-Konfigurationsblock gefunden“; `clear` leert alles in tests/test_dev_block_view.py
- [X] T006 [US1] `DevBlockView` mit `QStackedWidget` (Hinweis / Inhalt), horizontalem Splitter (links vertikaler Splitter mit `field_tree` und `drive_table`, rechts `hex_view`), Feldbaum-Aufbau, `show_missing`, `clear` laut contracts/dev-block-view.md in src/cmd_partitionscout/dev_block_view.py
- [X] T007 [US1] `QTabWidget` `top_tabs` mit „Partitionen“ und „DevBlock“ (Höhe max. 320, Tab 0 aktiv), in `_show_disk_set` `read_config_block`/`parse_dev_block` → `set_dev_block(…, layouts)` bzw. `show_missing()`, `close_project_file` → `dev_block_view.clear()` in src/cmd_partitionscout/main_window.py
- [X] T008 [US1] Hauptfenster-Tests: Tabs vorhanden und Reihenfolge, DevBlock nach Öffnen eines synthetischen Images gefüllt, Hinweis bei Image ohne Signatur, leer nach Schließen; bestehende Tests mit `partition_table_view.maximumHeight` ggf. anpassen in tests/test_main_window.py

**Checkpoint**: US1 lauffähig – Feldbaum vollständig, Laufwerksliste und Hex-Dump dürfen noch leer sein.

## Phase 4: User Story 2 – Laufwerke pro Slot als Liste (P1)

**Goal**: 56 Slot-Zeilen plus Zusatzzeilen mit Datei, Größe, Status und Farben.

**Independent Test**: `drive56.dhd` → 56 Zeilen, Slot 55 „Endmarke“ 3160064; `empty_x64sc_.dhd` → Slot 1 Endmarke 8388607, Slots 2–55 grau.

- [X] T009 [P] [US2] Tests für Slot-Status und `build_drive_rows`: Ende = Start von Slot k+1 (auch bei ungültigem Folge-Slot), `behind_end`, `end_marker` in Slot 0 (→ `.dhd` als Zusatzzeile), `no_end_marker` in Slot 55, `invalid_id_lun`, `duplicate` mit `duplicate_of`, `end_before_start` ohne Blöcke, „Datei fehlt“ bei fehlender LUN-Datei, Zusatzzeile für Datei ohne Tabelleneintrag mit angeordnetem Start, `disk_index` = Layout-Index, Tooltip enthält `DiskNote.detail`, kein Text mit „55“ als Gerätegrenze (data-model.md `DriveRow.status_text`, `DriveRow.severity`, `DriveRow.tooltip`) in tests/test_dev_block.py
- [X] T010 [US2] `build_drive_rows(dev_block, layouts)` implementieren (data-model.md `DriveRow.disk_index`, `DriveRow.file_name`, `DriveRow.file_size_bytes`, `DriveRow.start_block`; contracts/dev-block.md) in src/cmd_partitionscout/dev_block.py
- [X] T011 [P] [US2] View-Tests Teil 2: `drive_table` hat 12 Spalten und 56 + Zusatzzeilen, Texte für Endmarke/hinter Endmarke, graue bzw. rote Schrift, Tooltips, nicht editierbar, Einfachauswahl in tests/test_dev_block_view.py
- [X] T012 [US2] `drive_table` füllen (Spalten laut contracts/dev-block-view.md, Größen über `format_size` aus src/cmd_partitionscout/disk_layout.py, `disk_index` als `UserRole`), Zusammenfassung „Laufwerkstabelle“ im Feldbaum aus `summary_fields()` in src/cmd_partitionscout/dev_block_view.py
- [X] T013 [US2] Hauptfenster-Test mit synthetischem Set (2 LUN-Dateien, eine fehlend, eine ohne Tabelleneintrag): Zeilenanzahl, „Datei fehlt“, Zusatzzeile in tests/test_main_window.py

**Checkpoint**: US1 + US2 – vollständige Laufwerksliste.

## Phase 5: User Story 3 – Hex-Dump mit Hervorhebung (P2)

**Goal**: Hex-Dump $0400–$05FF, Hervorhebung der Bytes von Feld, Gruppe oder Slot; exklusive Auswahl zwischen den Listen.

**Independent Test**: Slot 1 wählen → $0501, $0539, $0571, $05A9 hervorgehoben; Feld „Geräteadresse“ → nur $05E1.

- [X] T014 [P] [US3] View-Tests Teil 3: Dump hat 32 Zeilen, Format der ersten Zeile, ASCII-Spalte; `highlighted_offsets()` nach Slot-Auswahl (data-model.md `DriveSlot.byte_offsets`), nach Feldauswahl (data-model.md `DevBlockField.byte_offsets`), nach Gruppenauswahl (Vereinigung bzw. $0500–$05DF), Zusatzzeile → leer, keine Auswahl → leer; Auswahl in einer Liste hebt die andere auf in tests/test_dev_block_view.py
- [X] T015 [US3] Hex-Dump-Text erzeugen, `extraSelections` für Hex- und ASCII-Positionen (research.md R6), Cursor auf ersten Offset, `highlighted_offsets()`, exklusive Auswahl mit `_updating`-Sperre (research.md R7) in src/cmd_partitionscout/dev_block_view.py

**Checkpoint**: US1–US3 – Dekodierung am Rohdump nachvollziehbar.

## Phase 6: User Story 4 – Laufwerk und Grafik verknüpfen (P2)

**Goal**: Auswahl eines Laufwerks markiert die Infobox in der Grafik und scrollt; Klick auf eine Infobox wählt den Slot.

**Independent Test**: Slot 1 wählen → „Datenträger 1“ markiert; Klick auf Infobox von Datenträger 2 → passende Zeile gewählt, Tab bleibt.

- [X] T016 [P] [US4] DiskView-Tests: `mark_disk(i)` setzt `marked_disk_index` und die Markierung genau einer Infobox, `mark_disk(None)`/ungültiger Index hebt sie auf, Klick auf Infobox sendet `disk_clicked(i)` und markiert, `select_key` lässt die Markierung unverändert, `set_disks` hebt sie auf in tests/test_disk_view.py
- [X] T017 [US4] `DiskInformationFrame.clicked` und `set_marked`, `DiskView.disk_clicked`, `marked_disk_index`, `mark_disk(index, scroll=True)` mit `ensureWidgetVisible`, Zurücksetzen in `_rebuild` (research.md R8) in src/cmd_partitionscout/disk_view.py
- [X] T018 [P] [US4] View-Tests Teil 4: `disk_selected` nur bei Benutzerauswahl (Index bzw. `None` für Endmarke/ungültig), `None` beim Wechsel in den Feldbaum, `select_disk_index` wählt Zeile ohne Signal, `None` hebt Auswahl auf in tests/test_dev_block_view.py
- [X] T019 [US4] `disk_selected` senden und `select_disk_index` implementieren in src/cmd_partitionscout/dev_block_view.py
- [X] T020 [US4] Verdrahtung `dev_block_view.disk_selected → disk_view.mark_disk` und `disk_view.disk_clicked → dev_block_view.select_disk_index` mit `_syncing_selection`, ohne Tabwechsel; Escape unverändert in src/cmd_partitionscout/main_window.py
- [X] T021 [US4] Hauptfenster-Tests: Synchronisation in beide Richtungen, Tab bleibt beim Infobox-Klick, Escape hebt nur die Partitionsauswahl auf, Markierung nach Schließen/Öffnen weg in tests/test_main_window.py

## Phase 7: Polish & Cross-Cutting

- [X] T022 Vollständigen Testlauf `QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest -q` ausführen und Fehler beheben
- [X] T023 Quickstart-Schritte aus specs/014-devblock-anzeige/quickstart.md prüfen (soweit offscreen möglich, sonst Bildschirmfoto per `QWidget.grab()` des Tabs mit `drive56.dhd`), Laufzeit für `test_data/drive56/` ≤ 2 s (SC-005)
- [X] T024 Status der Spec auf „Implemented“ setzen und Tasks abhaken in specs/014-devblock-anzeige/spec.md

## Dependencies & Execution Order

- Phase 1 → Phase 2 → US1 (T003–T008) → US2 → US3 → US4 → Polish.
- US2 braucht die Slot-Dekodierung aus T004; US3 braucht Feldbaum (T006) und Laufwerksliste (T012); US4 braucht die Laufwerksliste (T012), unabhängig von US3 – US3 und US4 können nach US2 in beliebiger Reihenfolge laufen.
- Innerhalb jeder Story: Tests zuerst (sollen fehlschlagen), dann Implementierung.

## Parallel Opportunities

- US1: T003 (Modelltests) und T005 (View-Tests) parallel; danach T004 und T006 parallel (verschiedene Dateien), dann T007/T008.
- US2: T009 und T011 parallel; T010 vor T012.
- US4: T016 und T018 parallel; T017 und T019 parallel (disk_view.py / dev_block_view.py), dann T020/T021.

## Implementation Strategy

- **MVP**: Phase 1–3 (US1) – der Tab zeigt bereits alle Felder des Konfigurationsblocks.
- Danach inkrementell US2 (Liste, ausdrücklicher Nutzerwunsch), US3 (Hex-Dump), US4 (Verknüpfung); nach jeder Phase vollständiger Testlauf.
- Kein Commit ohne ausdrücklichen Wunsch, kein Push (CLAUDE.md).
