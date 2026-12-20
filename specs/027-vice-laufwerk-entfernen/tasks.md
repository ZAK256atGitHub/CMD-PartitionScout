---

description: "Task list for feature 027"
---

# Tasks: Laufwerk entfernen im Testdaten-Generator

**Input**: Design documents from `/specs/027-vice-laufwerk-entfernen/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/files.md, quickstart.md

**Tests**: Ja. FR-011 und FR-013 verlangen automatische Tests.

- Alles, was ohne VICE läuft, bekommt pytest-Tests: Schema `[[remove_drive]]`, erwartete Tabelle, `parse_drive_table` mit Cursor-Markierung, `remove_drive` mit Ersatz-Session, Sollwerte, echtes Abbild mit und ohne `.s10`, Analyse-Log.
- Die Läufe mit VICE werden manuell nach quickstart.md geprüft, wie in Spec 021–026.

**Organization**:

- US1 (Vorversuch) ist erledigt.
- US2 (Werkzeug und Szenario) liefert das Abbild, auf dem US3 (Tests der Anwendung) aufbaut.
- Die Anwendung (`src/`), `evaluate.py` und `analyse()` in `tests/test_analysis_log.py` bleiben unverändert (research D5).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: kann parallel laufen (andere Datei, keine offene Abhängigkeit)
- **[Story]**: zugehörige User Story (US1–US3)

---

## Phase 1: User Story 1 – Klären, was „add drive“ beim Entfernen tut (Priority: P1)

**Goal**: belegt, wie „add drive“ entfernt und was danach in den Tabellen steht.

**Independent Test**: research.md R1–R3.

- [X] T001 [US1] Listing von „add drive“ v2.00 ausgewertet und Vorversuch in VICE (ID 1/LUN 0 aus `luns_grenze` entfernt, `$=P` mit und ohne `.s10`, Auswertung der Anwendung), festgehalten in specs/027-vice-laufwerk-entfernen/research.md R1–R3
- [X] T002 [US1] Klärung nach dem Vorversuch (ein Szenario `luns_entfernt`, `.s10` bleibt im Satz) in specs/027-vice-laufwerk-entfernen/spec.md, Abschnitt Clarifications

---

## Phase 2: Grundlagen (blockiert US2, US3)

- [X] T003 Ausgangslage sichern: `.venv/bin/python -m pytest -q --durations=10` laufen lassen, Zahl der Tests und Laufzeit als Nachtrag zu R4 in specs/027-vice-laufwerk-entfernen/research.md notieren (Vergleich für SC-006; am 16.12.2026 vor dem Feature: 802 Tests in 30,5 s)

---

## Phase 3: User Story 2 – Szenario mit entferntem Laufwerk (Priority: P1)

**Goal**: `build luns_entfernt` trägt Laufwerke ein, legt Partitionen an, entfernt ID 1/LUN 0 mit „add drive“ und legt den Satz samt Sollwerten gescrubbt ab (contracts/files.md).

**Independent Test**: quickstart.md Abschnitt 1 und 2.

### Tests für User Story 2 (vor der Umsetzung, müssen zuerst scheitern)

- [X] T004 [US2] Tests für das Schema in tests/test_vice_testdata_units.py: gültiges `[[remove_drive]]` ergibt `Scenario.removed_drives` mit `ScenarioRemoval.scsi_id`/`ScenarioRemoval.lun` (data-model.md `ScenarioRemoval`); jede Regel aus data-model.md „Prüfung beim Laden“ meldet `ScenarioError` mit Feld `remove_drive[i].…` (ohne `[[drive]]`, unbekannter Schlüssel, ID/LUN außerhalb oder keine Ganzzahl, ID 0/LUN 0, nicht im Szenario, `in_table = false`, doppelt); `final_drive_order` ohne entfernte Laufwerke (data-model.md `Scenario.removed_drives`, abgeleitet `final_drive_order`); alle Dateien in tools/vice_testdata/scenarios/ laden weiter mit `removed_drives == ()`
- [X] T005 [US2] Tests für `parse_drive_table` in tests/test_vice_testdata_units.py: Bildschirm „DRIVE HAS BEEN REMOVED.“ aus research.md R2 mit Zelle `  0   1 <` ergibt `((0, 0), (0, 1))`; der Bildschirm nach dem Eintragen (ohne Markierung) liefert unverändert dasselbe wie bisher
- [X] T006 [US2] Tests für `hdtools.remove_drive` mit Ersatz-Session in tests/test_vice_testdata_units.py (nach dem Muster der bisherigen Tests für `add_drive`): Tastenfolge RETURN, `R\r`, `Y\r`, *p*-mal `\x11`, `\r`, `Y` für Platz *p*; bei Rückfrage „REMOVE DEV. 0  LUN. 1“ statt der erwarteten ID/LUN antwortet sie mit `N` und wirft `HdToolsError`; „?DEVICE NOT PRESENT“ wirft `ConfigModeError`; Rückgabe ist die gelesene Tabelle
- [X] T007 [US2] Tests für Sollwerte in tests/test_vice_testdata_units.py: `expected_drive_order`/`drive_order_deviation` vergleichen bei `[[remove_drive]]` mit der Tabelle nach dem Entfernen; `build_expected` schreibt `scenario_values.removed_drives` nur bei `[[remove_drive]]` (data-model.md „Sollwerte“); für alle bisherigen Szenarien ist der Inhalt ohne neuen Schlüssel
- [X] T008 [US2] Test für `remove_drives` in tests/test_vice_testdata_units.py mit Ersatz für `open_config`: ruft je Eintrag einen Durchgang auf, berechnet den Platz aus der aktuell erwarteten Tabelle, startet bei `ScreenTimeout`/`ConfigModeError` neu (höchstens `MAX_HANG_RESTARTS`) und gilt als erledigt, wenn das Laufwerk danach in `drive_table_in_file` fehlt; Abweichung der Tabelle wirft `BuildError` („nichts abgelegt“)

### Umsetzung für User Story 2

- [X] T009 [US2] `[[remove_drive]]` in tools/vice_testdata/scenario.py: Datenklasse `ScenarioRemoval` (data-model.md `ScenarioRemoval.scsi_id`, `ScenarioRemoval.lun`), Feld `Scenario.removed_drives` (data-model.md `Scenario.removed_drives`), Eigenschaft `final_drive_order`, Prüfregeln nach data-model.md „Prüfung beim Laden“, Schlüssel `remove_drive` in der Liste erlaubter Schlüssel und in `_TOP_LEVEL_WITHOUT_INSTALL` (nicht mit `[[install]]` kombinierbar, spec.md Annahmen); Modul-Docstring ergänzen
- [X] T010 [US2] `parse_drive_table` in tools/vice_testdata/hdtools.py: Cursor-Markierung `<` am Ende einer Zelle übergehen (research.md R2, D3)
- [X] T011 [US2] `remove_drive(session, drive, slot)` in tools/vice_testdata/hdtools.py nach research.md R1/D3: Programm laden, Hinweis, `R`, Warnung „CONTINUE (Y/N)?“ mit `Y`, Auswahl „TO REMOVE“, `slot`-mal CRSR runter, RETURN, Rückfrage „REMOVE DEV. d  LUN. l“ prüfen (sonst `N` und `HdToolsError`), `Y`, auf „DRIVE HAS BEEN REMOVED.“ und `READY.` warten, Tabelle mit `parse_drive_table` zurückgeben; Texte als Konstanten neben den `ADD_DRIVE_*`; „SORRY... THE SYSTEM DRIVE“ in die Fehlertexte
- [X] T012 [US2] `expected_drive_order` und `build_expected` in tools/vice_testdata/expected.py: erwartete Tabelle ohne entfernte Laufwerke, `scenario_values.removed_drives` nur bei Einträgen (data-model.md „Sollwerte“)
- [X] T013 [US2] `remove_drives(...)` in tools/vice_testdata/build.py nach dem Muster von `add_drives` und Einbindung in `build_scenario` nach den Partitionsschritten und dem Eintragen der übrigen Laufwerke: Schritt „1 Laufwerk entfernt“ bzw. „N Laufwerke entfernt“, Ausgabe je Laufwerk wie contracts/files.md, Diagnose unter `diag/…/haenger-remove-drive-<n>/`, `drive_table` danach für `drive_order_deviation`; die LUN-Datei bleibt liegen, die Prüfung der LUN-Dateinamen bleibt gültig. Nach einem Neustart wegen eines Hängers stammt die Tabelle wie beim Eintragen (Spec 024) aus `drive_table_in_file`, nicht vom Bildschirm; das Werkzeug gibt dann einen Hinweis aus („Laufwerkstabelle aus der Datei gelesen“), damit es im Protokoll des Baus sichtbar ist
- [X] T014 [US2] Szenario tools/vice_testdata/scenarios/luns_entfernt.toml nach contracts/files.md anlegen: Laufwerke und Partitionen wie luns_grenze.toml (Kommentar mit Lage), `[[remove_drive]]` ID 1/LUN 0, `expected_hints` mit „ID 1 / LUN 0 steht nicht in der Laufwerkstabelle“
- [X] T015 [US2] Unit-Tests T004–T008 grün: `.venv/bin/python -m pytest -q tests/test_vice_testdata_units.py`
- [X] T016 [US2] VICE-Läufe nach quickstart.md Abschnitt 2: `build luns_entfernt` (neu), zweiter Lauf `UNVERÄNDERT`, `build luns_grenze` `UNVERÄNDERT`; prüfen, dass der Manifesteintrag von `luns_entfernt` `lun_files` für `.s01` und `.s10` enthält (beide vollständig genullt) und der Bau „gescrubbt und Auswertung verglichen“ ohne Abweichung meldet (FR-010); Dauer, Größe der Dateien in test_data/real/ und Auffälligkeiten als Nachtrag zu R4 in specs/027-vice-laufwerk-entfernen/research.md

**Checkpoint**: `test_data/real/luns_entfernt.*` und Manifesteintrag liegen vor; ganze Testsuite grün.

---

## Phase 4: User Story 3 – Anwendung wertet den Satz aus, Tests halten das Verhalten fest (Priority: P2)

**Goal**: Die Testsuite hält die Auswertung von `luns_entfernt` mit und ohne `.s10` fest (data-model.md „Auswertung der Anwendung“).

**Independent Test**: quickstart.md Abschnitt 3.

- [X] T017 [P] [US3] Tests in tests/test_real_images.py: `luns_entfernt` mit `.s10` hat drei Datenträger mit ID/LUN, Start und Blöcken laut data-model.md, `.s10` mit „nicht in Laufwerkstabelle“; Partitionen wie `c64.partitions`; Tabelle der DHD-Datei wie `c64.drives`; Hinweise genau `expected_hints`, keine Fehler. Ohne `.s10` (Kopie über `real_set_copy`, Datei löschen): zwei Datenträger, Partition 3 und 4 reichen über das Ende, sonst keine Hinweise und keine Fehler. Prüfen, ob die parametrisierten Tests über alle Szenarien `luns_entfernt` automatisch einschließen
- [X] T018 [P] [US3] Tests in tests/test_analysis_log.py: Abdeckungstest (`assert_view_hints_in_log` aus tests/log_coverage.py) für `luns_entfernt` mit und ohne `.s10`; Log-Einträge zu den Laufwerken (Startblöcke 0, 8192, `.s10` hinten ab 12288 mit Hinweis) und zu Partition 3 und 4 ohne `.s10`
- [X] T019 [US3] Zeigt T017/T018 einen Absturz oder falschen Wert der Anwendung, als eigenen Bugfix behandeln und das Analyse-Log nach CLAUDE.md mitziehen (FR-012); fehlende Hinweise nur in research.md R3 und docs/OFFENE_PUNKTE.md festhalten

**Checkpoint**: ganze Testsuite grün.

---

## Phase 5: Polish & Cross-Cutting Concerns

- [X] T020 [P] tools/vice_testdata/README.md: Abschnitt „Laufwerk entfernen (`[[remove_drive]]`)“ mit Format, Ablauf von „add drive“ mit `R`, Verhalten der Tabelle (research.md R1/R2), Szenariotabelle um `luns_entfernt` ergänzen, Dauer
- [X] T021 [P] docs/OFFENE_PUNKTE.md: Punkt „Laufwerk entfernen mit ‚add drive‘“ abhaken mit Befunden (R1–R3); bei „Partitionen auf fehlenden Datenträgern“ (B2) den Befund aus R3 (Partitionen auf ausgetragenem Laufwerk ohne Hinweis) und `luns_entfernt` als Testgrundlage ergänzen; bei B1b vermerken, dass `luns_entfernt` dafür nicht direkt taugt (keine Datei gekürzt)
- [X] T022 SC-006 prüfen: `.venv/bin/python -m pytest -q --durations=10`, Vergleich mit T003 als Nachtrag zu R4 in specs/027-vice-laufwerk-entfernen/research.md; Status in specs/027-vice-laufwerk-entfernen/spec.md auf „Implemented“

---

## Dependencies & Execution Order

- Phase 1 ist erledigt.
- T003 vor allem anderen.
- US2: Tests T004–T008 vor der Umsetzung. T009 vor T011–T014; T010 vor T011; T011 und T012 vor T013; T013 und T014 vor T016; T015 vor T016.
- US3 (T017–T019) nach T016, weil die Tests das eingecheckte Abbild brauchen.
- Phase 5 zum Schluss; T022 als letzte Aufgabe.

## Parallel Example: User Story 2

```text
T010 tools/vice_testdata/hdtools.py (parse_drive_table)  |  T012 tools/vice_testdata/expected.py  |  T014 Szenariodatei
```

T004–T008 stehen alle in tests/test_vice_testdata_units.py und werden nacheinander geschrieben.

## Parallel Example: User Story 3

```text
T017 tests/test_real_images.py
T018 tests/test_analysis_log.py
```

## Implementation Strategy

- **MVP**: Phase 3 (US2). Danach liegt das echte Abbild eingecheckt vor und läuft durch die bestehenden parametrisierten Tests.
- Danach US3 mit gezielten Tests für beide Fälle (mit und ohne `.s10`), dann Dokumentation.
- Nach jedem Checkpoint die ganze Testsuite laufen lassen. Commit nur auf ausdrücklichen Wunsch (CLAUDE.md).
