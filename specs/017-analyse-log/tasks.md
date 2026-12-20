---

description: "Task list for feature 017"
---

# Tasks: Analyse-Log

**Input**: Design documents from `/specs/017-analyse-log/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/analysis-log.md, contracts/analysis-log-view.md

**Tests**: Ja. SC-001, SC-003, SC-005 und SC-007 verlangen automatische Prüfungen; wie bei 012–016 werden Modell, View und Hauptfenster mit pytest geprüft (Qt offscreen, `QT_QPA_PLATFORM=offscreen`).

## Format: `[ID] [P?] [Story] Description`

## Phase 1: Setup

- [X] T001 Leere Module mit Modul-Docstring (Verweis auf Spec 017) anlegen: src/cmd_partitionscout/analysis_log.py (Qt-frei) und src/cmd_partitionscout/analysis_log_view.py

## Phase 2: Foundational (blockiert alle Stories)

**Purpose**: Datenmodell des Logs und die Erweiterungen bestehender Module, ohne die kein Log ohne zweites Lesen entstehen kann (research.md R1–R4).

- [X] T002 [P] Tests für `ProjectFileManager.last_attempt`: Erfolg (alle Felder laut data-model.md `OpenAttempt.found_files`, `OpenAttempt.locked_files`, `OpenAttempt.file_size_bytes`, `OpenAttempt.result`), falsche Endung (`OpenAttempt.extension_ok` False, `OpenAttempt.resolved_path` None), Datei fehlt (`OpenAttempt.exists` False), Verzeichnis (`OpenAttempt.is_file` False), Sperre scheitert bei LUN-Datei (`OpenAttempt.locked_files` enthält nur die zuvor gesperrten, `OpenAttempt.failed_path` = LUN-Datei), dieselbe Datei erneut (`OpenAttempt.already_open` True, `OpenAttempt.found_files` = bisherige `current_files`, `OpenAttempt.locked_files` leer, `OpenAttempt.file_size_bytes` aus `current_files[0]`); `close()` lässt `last_attempt` stehen; Rückgabewerte von `open` unverändert in tests/test_project_file.py
- [X] T003 [P] `OpenAttempt` als frozen Dataclass anlegen (data-model.md `OpenAttempt.selected_path`, `OpenAttempt.resolved_path`, `OpenAttempt.extension_ok`, `OpenAttempt.exists`, `OpenAttempt.is_file`, `OpenAttempt.file_size_bytes`, `OpenAttempt.already_open`, `OpenAttempt.found_files`, `OpenAttempt.locked_files`, `OpenAttempt.result`, `OpenAttempt.failed_path`) und `ProjectFileManager.last_attempt` in `open` an allen Rückkehrpunkten setzen, einschließlich des Falls „dieselbe Datei erneut“ laut data-model.md „Erneutes Öffnen derselben Datei“, ohne das bisherige Verhalten zu ändern (research.md R2) in src/cmd_partitionscout/project_file.py
- [X] T004 [P] Tests für `signature_candidates(file_size, found_x)`: Treffer bei X = 0 → (0,), Treffer bei X = 256 → (0, 128, 256), kein Treffer → alle X, deren Signatur noch in die Datei passt, Datei 0 Byte → (); `find_cmd_hd_signature` liefert für bestehende Fälle unveränderte Ergebnisse in tests/test_dhd_analysis.py
- [X] T005 [P] `signature_candidates` implementieren und in `find_cmd_hd_signature` für die Schrittfolge verwenden (research.md R4, contracts/analysis-log.md „Erweiterungen“) in src/cmd_partitionscout/dhd_analysis.py
- [X] T006 [P] Tests für die Partitionstabelle: `entry_decision` (Typ $00 → `empty`, gültige Systempartition 0 → `accepted`, Systemtyp mit Nummer ≠ 0 bzw. falschem Start → `rejected_system` mit Grund; data-model.md `EntryDecision.kind`, `EntryDecision.reason`), `overlapping_pairs` (keine, ein Paar, gleiche Starts), `invalid_chain`/`unexpected_end_of_file` liefern `location`, bis dahin gelesene `sectors` und `stop_offset` (data-model.md `PartitionTableResult.stop_offset`); Ergebnisse bei `success` unverändert in tests/test_partition_table.py
- [X] T007 `PartitionTableResult.stop_offset: int | None = None` ergänzen (data-model.md `PartitionTableResult.stop_offset`) in src/cmd_partitionscout/partition_model.py
- [X] T008 `EntryDecision` (data-model.md `EntryDecision.kind`, `EntryDecision.reason`), `entry_decision(raw_entry, partition_number, location)` und `overlapping_pairs(partitions)` als reine Funktionen herausziehen, `read_partition_table` nutzt beide (Logger-Warnung für Überlappungen bleibt) und gibt bei Abbruch `location`, `sectors` und `stop_offset` zurück (research.md R3) in src/cmd_partitionscout/partition_table.py
- [X] T009 Grundmodell anlegen: Konstanten `INFO`/`HINT`/`ERROR` mit Rangfolge und Anzeigetexten, frozen Dataclasses `LogTarget`, `LogEntry`, `LogStep`, `AnalysisLog` mit den abgeleiteten Eigenschaften (data-model.md `LogTarget.kind`, `LogTarget.value`, `LogEntry.number`, `LogEntry.severity`, `LogEntry.values`, `LogEntry.target`, `LogEntry.explanations`, `LogStep.number`, `LogStep.own_severity`, `LogStep.skipped`, `LogStep.entries`, `AnalysisLog.success`, `AnalysisLog.opened_at`, `AnalysisLog.steps`; abgeleitet `LogStep.severity`, `LogStep.hint_count`, `LogStep.error_count`, `LogStep.expanded_initially`, `AnalysisLog.entry_count`, `AnalysisLog.hint_count`, `AnalysisLog.error_count`) in src/cmd_partitionscout/analysis_log.py
- [X] T010 [P] Tests für das Grundmodell: `LogStep.severity` = Maximum aus eigener Stufe und Einträgen, Zähler, `expanded_initially` nur bei ERROR, `entry_count` = Schritte + Einträge in tests/test_analysis_log.py

**Checkpoint**: Erweiterungen der bestehenden Module grün, bestehende Gesamtsuite unverändert grün.

## Phase 3: User Story 1 – Nachvollziehen, wie eine Datei ausgewertet wurde (P1) 🎯 MVP

**Goal**: Nach erfolgreichem Öffnen zeigt der Reiter „Analyse“ die Hauptschritte 1–10 mit Einzeleinträgen in einfacher Sprache, Werten getrennt, Glossar-Tooltips; leer nach dem Schließen.

**Independent Test**: `test_data/drive56.dhd` öffnen → Reiter „Analyse“ zeigt zehn nummerierte Schritte; Schritt 6 aufgeklappt hat 56 Einträge, Slot 55 „Endmarke“ mit Tabellenende 3160064; Schließen → „Noch keine Datei geöffnet“.

- [X] T011 [P] [US1] Tests für `build_open_log` mit synthetischen Images aus tests/lun_fixtures.py: Reihenfolge und Titel der Schritte 1–10 (data-model.md „Hauptschritte und Quellen“), lückenlose Nummern, Schritt 2 je gefundene Datei plus Sammeleintrag nicht vorhandener Namen, Schritt 3 je gesperrte Datei, Schritt 4 Einzeleinträge bzw. Sammeleintrag ab > 100 Stellen, Schritt 5 Kernwerte, Schritt 6 genau 56 Einträge „6.1“–„6.56“ mit `LogTarget("slot", n)`, Schritt 7 je Sektor mit Verkettung, je belegter Eintrag, „n leere Einträge übersprungen“ je Sektor, Schritt 8 je Datenträger mit Begründung, Schritt 9 je mehrteilige Partition, Schritt 10 Zusammenfassung; ohne Signatur: Schritte 5–7 und 9 `skipped` mit Grund, Schritt 8 vorhanden; Partitionstabelle mit Kettenfehler nennt `stop_offset`; Werte stehen in `values` (kein „$“ im `text`, Offset-Schreibweise „$05F0“ bzw. „Datei $0005F0“ laut contracts/analysis-log.md); erneutes Öffnen derselben Datei (`OpenAttempt.already_open`) ergibt Schritt 2 mit den weiterverwendeten Dateien und Schritt 3 „bereits gesperrt“; kein Text erwähnt eine 55-Geräte-Grenze; jeder Glossarbegriff höchstens einmal als Erklärung, beim ersten Vorkommen; echte Daten `drive56.dhd` (SC-001) und `empty_x64sc_.dhd` (SC-002), skip wenn fehlend, in tests/test_analysis_log.py
- [X] T012 [US1] `GLOSSARY` und Hilfsfunktion zum Anhängen der Erklärung beim ersten Vorkommen (research.md R7) in src/cmd_partitionscout/analysis_log.py
- [X] T013 [US1] Schrittbauer 1–4 implementieren: „Datei prüfen“, „Zugehörige LUN-Dateien suchen“ (Namensregel in einfacher Sprache, `format_size` aus src/cmd_partitionscout/disk_layout.py), „Dateien sperren“ (inkl. Fall `OpenAttempt.already_open` laut data-model.md „Erneutes Öffnen derselben Datei“), „CMD-HD-Signatur suchen“ mit `signature_candidates` und Zusammenfassung > 100 (contracts/analysis-log.md) in src/cmd_partitionscout/analysis_log.py
- [X] T014 [US1] Schrittbauer 5–6 implementieren: „Konfigurationsblock lesen“ aus `DevBlock.fields`/`os_entries` mit `LogTarget("field", offset)`, „Laufwerkstabelle auswerten“ je `DevBlock.slots` mit Entscheidungstexten laut spec FR-010 und Tabellenende aus `DriveMap.end_block` (research.md R5) in src/cmd_partitionscout/analysis_log.py
- [X] T015 [US1] Schrittbauer 7 implementieren: Lage, Sektoren mit Verkettung bzw. „Ende der Kette“, belegte Einträge über `entry_decision` mit `LogTarget("partition", partition_id)` für übernommene, Sammeleintrag leerer Einträge, `overlapping_pairs`, Abbruch mit `stop_offset` (spec FR-011) in src/cmd_partitionscout/analysis_log.py
- [X] T016 [US1] Schrittbauer 8–10 implementieren: „Datenträger anordnen“ je `DiskLayout` (Start, eigener Bereich, angezeigte Länge, Begründung laut spec FR-012) mit `LogTarget("disk", index)`, „Partitionen den Datenträgern zuordnen“ aus `parts_by_disk`, „Ergebnis“; übersprungene Schritte mit Grund (spec FR-015); Gesamtfunktion `build_open_log` laut contracts/analysis-log.md in src/cmd_partitionscout/analysis_log.py
- [X] T017 [P] [US1] View-Tests Teil 1: `set_log` erzeugt ein Top-Level-Item je Schritt und Kinder je Eintrag, 4 Spalten „Nr.“/„Stufe“/„Schritt“/„Werte“, Kopfzeile mit Dateiname, Pfad und Zeitpunkt, Tooltip mit Erklärung; `clear` zeigt `EMPTY_MESSAGE`; Zeilen umbrechen in tests/test_analysis_log_view.py
- [X] T018 [US1] `AnalysisLogView` aufbauen: Kopfzeile (`QLabel`), Werkzeugzeile mit „Alle aufklappen“/„Alle zuklappen“ (Kopieren/Speichern als deaktivierte Platzhalter), `QTreeWidget` mit Spalten und Wortumbruch, `set_log`, `clear`, `log()`, Tooltips aus `explanations` (contracts/analysis-log-view.md, research.md R6) in src/cmd_partitionscout/analysis_log_view.py
- [X] T019 [US1] Reiter „Analyse“ als dritten Tab in `top_tabs` einfügen (aktiver Reiter beim Öffnen unverändert, spec FR-001), am Ende von `_show_disk_set` `build_open_log(...)` aus denselben Objekten mit `project_file_manager.last_attempt` und `datetime.now()` aufrufen und `set_log`; `close_project_file` → `analysis_log_view.clear()` in src/cmd_partitionscout/main_window.py
- [X] T020 [US1] Hauptfenster-Tests: drei Reiter in Reihenfolge, aktiver Reiter bleibt nach dem Öffnen, Log nach Öffnen eines synthetischen Images gefüllt, erneutes Öffnen derselben Datei erzeugt ein neues Log, leer nach Schließen in tests/test_main_window.py

**Checkpoint**: MVP – Log vollständig lesbar.

## Phase 4: User Story 2 – Probleme auf einen Blick erkennen (P1)

**Goal**: Stufen Info/Hinweis/Fehler mit Icon und Farbe, Zähler am Schritt, Fehler-Schritte aufgeklappt; alle Hinweise der übrigen Ansichten im Log.

**Independent Test**: `test_data/drive56/drive56.dhd` öffnen → betroffene Einträge orange/rot, Schritt zeigt „(n Hinweise)“, Schritte mit Fehler aufgeklappt.

- [X] T021 [P] [US2] Tests für die Stufenzuordnung laut data-model.md „Zuordnung der Stufen“: jede `DiskNote`-Art, rote Slot-Status, `behind_end` INFO, `shortened` INFO, Partition `extends_beyond_file_end`, Überlappung, verworfene Systempartition und reserviertes Feld ≠ $00 als HINT; Abdeckungstest SC-003: synthetisches Set mit fehlender Datei, Datei ohne Tabelleneintrag, gekürztem Eintrag, Datei ≠ Vielfaches von 512, fehlender Endmarke, ungültigem und doppeltem Slot, überlanger und überlappender Partition – für jeden Hinweis von `DiskLayout.notes`, `build_drive_rows` (rote Zeilen) und jede Partitionswarnung existiert genau ein Log-Eintrag mit gleicher Aussage in tests/test_analysis_log.py
- [X] T022 [US2] Stufen in allen Schrittbauern gemäß data-model.md `LogEntry.severity` und „Zuordnung der Stufen“ setzen und Texte der Hinweise an `DiskNote.short`/`detail` bzw. DevBlock-Statustexte angleichen (spec FR-019) in src/cmd_partitionscout/analysis_log.py
- [X] T023 [P] [US2] View-Tests Teil 2: Spalte „Stufe“ mit Text und Icon, Vordergrundfarbe Fehler `#b00000`/Hinweis `#c05800`, Schritt-Titel mit „(2 Hinweise, 1 Fehler)“, aufgeklappt genau die Schritte mit `expanded_initially` in tests/test_analysis_log_view.py
- [X] T024 [US2] Stufen-Darstellung (Standard-Icons `QStyle.SP_MessageBoxInformation/Warning/Critical`, Farben), Zähler im Schritt-Titel, Anfangs-Aufklappzustand (spec FR-018, FR-020) in src/cmd_partitionscout/analysis_log_view.py

**Checkpoint**: US1 + US2 – Problemstellen sofort sichtbar.

## Phase 5: User Story 3 – Fehlgeschlagenes Öffnen verstehen (P2)

**Goal**: Auch gescheiterte Öffnungsversuche erzeugen ein Log bis zum Abbruch; der abgebrochene Dateidialog ändert nichts.

**Independent Test**: LUN-Datei sperren (Fake-Backend) und öffnen → Log endet mit „Öffnen abgebrochen“, nennt die Datei und die Freigabe der Sperren; Meldungsfenster wie bisher.

- [X] T025 [P] [US3] Tests für `build_failed_open_log`: je `LockResult` (falsche Endung, nicht gefunden, kein Zugriff, gesperrt bei DHD bzw. LUN-Datei) endet das Log nach Schritt 1, 2 oder 3 mit dem Schritt „Öffnen abgebrochen“ (ERROR) mit dem übergebenen Meldungstext; bei Sperrfehler Einträge für gesperrte Dateien und „Die Sperren wurden wieder freigegeben“; `still_open` gesetzt → INFO-Eintrag „Weiterhin wird <Name> angezeigt“; `AnalysisLog.success` False (SC-005) in tests/test_analysis_log.py
- [X] T026 [US3] `build_failed_open_log(attempt, error_message, still_open, opened_at)` implementieren, Schrittbauer 1–3 wiederverwenden (contracts/analysis-log.md, data-model.md `OpenAttempt.failed_path`, `OpenAttempt.locked_files`) in src/cmd_partitionscout/analysis_log.py
- [X] T027 [US3] In `open_project_file` bei Fehlschlag vor `QMessageBox.warning` das Log mit `_open_error_message(...)` und `project_file_manager.current_file` als `still_open` setzen; abgebrochener Dialog bleibt ohne Wirkung auf das Log in src/cmd_partitionscout/main_window.py
- [X] T028 [US3] Hauptfenster-Tests mit Fake-Lock-Backend und gepatchtem `QFileDialog`/`QMessageBox`: Fehlschlag ohne geöffnete Datei, Fehlschlag mit geöffneter Datei (Log ersetzt, „Weiterhin wird …“, Ansichten unverändert), abgebrochener Dialog lässt Log unverändert in tests/test_main_window.py

**Checkpoint**: Auch Fehlschläge sind protokolliert.

## Phase 6: User Story 4 – Vom Log zur Ansicht springen (P2)

**Goal**: Doppelklick bzw. Kontextmenü „Anzeigen“ springt zu Slot/Feld (DevBlock), Partition (Partitionen) oder Datenträger (Grafik).

**Independent Test**: `drive56.dhd`, Eintrag „Slot 3“ doppelklicken → Reiter DevBlock aktiv, Slot 3 gewählt, Grafik markiert Datenträger 3.

- [X] T029 [P] [US4] Tests für `DevBlockView.select_slot` (Zeile gewählt, Bytes hervorgehoben, `disk_selected` mit Index bzw. `None`) und `select_field` (erstes passendes Feld gewählt, Gruppe aufgeklappt, Laufwerkswahl aufgehoben, Bytes hervorgehoben) in tests/test_dev_block_view.py
- [X] T030 [US4] `select_slot(slot)` und `select_field(offset)` laut contracts/analysis-log-view.md implementieren, bestehende Hervorhebung und `_updating`-Logik nutzen in src/cmd_partitionscout/dev_block_view.py
- [X] T031 [P] [US4] View-Tests Teil 3: Doppelklick auf Item mit Ziel löst `target_activated(LogTarget)` aus, ohne Ziel nicht; Kontextmenü „Anzeigen“ aktiv nur mit Ziel; Tooltip enthält „Doppelklick: anzeigen“ in tests/test_analysis_log_view.py
- [X] T032 [US4] Signal `target_activated`, Doppelklick-Handler, Kontextmenü „Anzeigen“, Tooltip-Zusatz für Items mit `LogEntry.target` (data-model.md `LogTarget.kind`, `LogTarget.value`) in src/cmd_partitionscout/analysis_log_view.py
- [X] T033 [US4] `_on_log_target(target)` laut contracts/analysis-log-view.md („MainWindow“): `slot`/`field` → DevBlock-Reiter + `select_slot`/`select_field`, `partition` → Partitionen-Reiter + Auswahl + Grafik-Sync wie `_on_table_partition_selected`, `disk` → `mark_disk` + `select_disk_index` ohne Reiterwechsel, nicht existierende Ziele ignorieren; Signal verbinden in src/cmd_partitionscout/main_window.py
- [X] T034 [US4] Hauptfenster-Tests: je Zielart aktiver Reiter, Auswahl in der Zielansicht und Markierung in der Grafik; Partitionsziel bei ungültiger Partitionstabelle ohne Wirkung in tests/test_main_window.py

**Checkpoint**: Log mit allen Ansichten verknüpft.

## Phase 7: User Story 5 – Log weitergeben (P3)

**Goal**: Kopieren in die Zwischenablage und Speichern als UTF-8-Textdatei, vollständig unabhängig vom Aufklappzustand.

**Independent Test**: Nach dem Öffnen „Kopieren“ → Zwischenablage enthält alle Ebenen eingerückt; „Speichern …“ schlägt `<stem>_analyse.txt` im Ordner der DHD vor.

- [X] T035 [P] [US5] Tests für `log_to_text`: Kopfzeilen (Name, Pfad, Zeitpunkt `%d.%m.%Y %H:%M:%S`, Ergebnis mit Zählern), Einrückung 2 Leerzeichen je Ebene, Format `Nr.  [Stufe]  Text  |  Werte`, leere Werte ohne „|“, Erklärungen als eingerückte Zeile „(Begriff: …)“, Zeilenzahl ohne Kopf/Erklärungen = `AnalysisLog.entry_count` (SC-007) in tests/test_analysis_log.py
- [X] T036 [US5] `log_to_text(log)` implementieren (contracts/analysis-log.md, research.md R8) in src/cmd_partitionscout/analysis_log.py
- [X] T037 [P] [US5] View-Tests Teil 4: „Kopieren“ legt `log_to_text` in die Zwischenablage (auch bei zugeklappten Schritten), Strg+C auf der Liste ebenso; `save_to_file(path)` schreibt UTF-8 und liefert True; Schreibfehler (Pfad in nicht existierendem Ordner) → `QMessageBox.warning` gepatcht, Rückgabe False; abgebrochener Dialog → False ohne Meldung; Vorschlagsname `<stem>_analyse.txt` im Ordner der DHD; bei leerem Log beide Schaltflächen deaktiviert in tests/test_analysis_log_view.py
- [X] T038 [US5] „Kopieren“ (`QGuiApplication.clipboard()`, `QShortcut` Strg+C mit Widget-Kontext auf der Liste) und „Speichern …“ (`QFileDialog.getSaveFileName`, `Path.write_text(encoding="utf-8")`, `OSError` → Meldung) aktivieren bzw. bei leerem Log deaktivieren (spec FR-025–FR-027) in src/cmd_partitionscout/analysis_log_view.py

**Checkpoint**: Alle Stories umgesetzt.

## Phase 8: Polish & Cross-Cutting

- [X] T039 Texte durchsehen: einfache, vollständige deutsche Sätze, einheitliche Begriffe wie Spec 012–016, keine 55-Geräte-Grenze, keine Hex-Werte im Text (spec FR-016, FR-017) in src/cmd_partitionscout/analysis_log.py
- [X] T040 Gesamtsuite `QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest -q` ausführen und Regressionen beheben; Öffnungszeit von `test_data/drive56/drive56.dhd` messen (SC-006, ≤ 2 s)
- [X] T042 Oberen Bereich bei aktivem Reiter „Analyse“ auf 3/5 der Höhe vergrößern (spec FR-001a), Test in tests/test_main_window.py; umgesetzt in src/cmd_partitionscout/main_window.py
- [X] T043 Speichern als strukturierte Markdown-Datei: `log_to_markdown` in src/cmd_partitionscout/analysis_log.py, `save_to_file` mit `.md` in src/cmd_partitionscout/analysis_log_view.py, Tests in tests/test_analysis_log.py und tests/test_analysis_log_view.py (spec FR-026)
- [X] T044 Sprungziele erkennbar machen: Spalte „Anzeigen in“, Hand-Mauszeiger, Hinweiszeile, Schaltfläche „Anzeigen“ in src/cmd_partitionscout/analysis_log_view.py, Tests in tests/test_analysis_log_view.py (spec FR-024)
- [X] T041 Manuelle Prüfung nach specs/017-analyse-log/quickstart.md (Schritte 1–10) durchführen und Abweichungen beheben

## Dependencies & Execution Order

### Phasen

- **Setup (1)** → **Foundational (2)** → User Stories.
- **US1 (3)** hängt nur von Phase 2 ab und ist das MVP.
- **US2 (4)** baut auf den Schrittbauern von US1 auf (T013–T016) und der View aus T018.
- **US3 (5)** braucht T013 (Schrittbauer 1–3) und T018/T019; unabhängig von US2.
- **US4 (6)** braucht die Ziele aus T014–T016 und die View aus T018; unabhängig von US2/US3.
- **US5 (7)** braucht nur das Modell (T009) und die View (T018); unabhängig von US2–US4.
- **Polish (8)** nach allen gewünschten Stories.

### Innerhalb der Phasen

- T002 ∥ T004 ∥ T006 ∥ T010 (Tests, verschiedene Dateien); T003 ∥ T005 (verschiedene Dateien); T007 → T008; T009 vor T010-Umsetzung.
- US1: T011 und T017 parallel zu Beginn; T012 → T013 → T014 → T015 → T016 (gleiche Datei); T018 nach T009; T019 nach T016 und T018; T020 nach T019.
- US2: T021 ∥ T023; T022 nach T016; T024 nach T018.
- US3: T025 → T026 → T027 → T028.
- US4: T029 ∥ T031; T030, T032 parallel (verschiedene Dateien); T033 nach T030 und T032; T034 zuletzt.
- US5: T035 ∥ T037; T036 → T038.

## Parallel Example: User Story 1

```text
# Gleichzeitig starten (verschiedene Dateien):
T011 Tests build_open_log            → tests/test_analysis_log.py
T017 View-Tests Teil 1               → tests/test_analysis_log_view.py
T018 AnalysisLogView aufbauen        → src/cmd_partitionscout/analysis_log_view.py
# danach nacheinander in analysis_log.py: T012 → T013 → T014 → T015 → T016
```

## Parallel Example: User Story 4

```text
T029 Tests select_slot/select_field  → tests/test_dev_block_view.py
T031 View-Tests Sprungziele          → tests/test_analysis_log_view.py
T030 select_slot/select_field        → src/cmd_partitionscout/dev_block_view.py
T032 target_activated                → src/cmd_partitionscout/analysis_log_view.py
```

## Implementation Strategy

### MVP (nur US1)

1. Phase 1 und 2 abschließen; die bestehende Suite muss grün bleiben (die Erweiterungen ändern keine Ergebnisse).
2. Phase 3 (US1): Log mit allen Schritten im Reiter „Analyse“.
3. **Stopp und prüfen**: `drive56.dhd` öffnen, Schritte 1–10 lesen (quickstart.md Schritte 1, 9 und 10).

### Inkrementell

1. US1 → Log lesbar (MVP)
2. US2 → Stufen und Farben; Abdeckungstest SC-003
3. US3 → Fehlschläge protokolliert
4. US4 → Sprungziele
5. US5 → Kopieren/Speichern
6. Polish

Jede Story ist nach ihrem Checkpoint einzeln lauffähig und testbar. Commits nur auf ausdrücklichen Wunsch, kein Push (CLAUDE.md).
