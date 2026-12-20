---

description: "Task list for feature 022"
---

# Tasks: Gelöschte Partitionen im Testdaten-Generator

**Input**: Design documents from `/specs/022-vice-geloeschte-partitionen/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/cli.md, contracts/files.md, quickstart.md

**Tests**: Ja. FR-003, FR-011 und FR-012 verlangen automatische Tests.

- Alles, was ohne VICE läuft, bekommt pytest-Tests: Schrittformat, Sollwerte, Blättern beim Löschen, Ablauf der Schritte mit Neustart.
- Die Läufe mit VICE werden manuell nach quickstart.md geprüft, wie in Spec 021.

**Organization**: Die Aufgaben sind nach User Story gruppiert. US2 braucht das eingecheckte Abbild aus US1. US3 prüft den in US1 gebauten Ablauf auf Fehlerfälle und Laufzeit.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: kann parallel laufen (andere Datei, keine offene Abhängigkeit)
- **[Story]**: zugehörige User Story (US1–US3)

---

## Phase 1: Setup

**Purpose**: offenen Punkt aus research.md R2 klären, bevor `delete_partition` geschrieben wird

- [X] T001 Probelauf Löschdialog (research.md R2).
  - Ein Wegwerfskript unter dem Scratchpad, nicht im Repo, nutzt die bestehenden Bausteine aus `tools/vice_testdata/` (`ViceSession`, `install_dos`, `enter_config_mode`, `create_partition`): HD-DOS installieren, Partitionen 1, 2 und 3 anlegen, dann im Hauptmenü `5` drücken.
  - Bildschirmtext und Bildschirmfoto festhalten, und zwar nach der Vorauswahl, nach einmal `+`, nach `RETURN` (Rückfrage „DELETE THIS PARTITION? (Y/N)“) und nach `N`.
  - Festhalten: ob `hdtools._ENTRY_ROW` die Zeile der Auswahl erkennt, welche Nummer vorausgewählt ist und ob `N` direkt ins Hauptmenü führt.
  - Ergebnis als Nachtrag unter R2 in specs/022-vice-geloeschte-partitionen/research.md eintragen.
  - VICE im Hintergrund starten, mit `python3 -u`. Danach nur die selbst gestarteten Prozesse beenden.

---

## Phase 2: Foundational (blockiert alle Stories)

**Purpose**: absichern, dass die bisherigen Szenarien unverändert bleiben (FR-002, FR-013), bevor am Szenariomodell etwas geändert wird

- [X] T002 Test in tests/test_vice_testdata_units.py anlegen. Für jedes eingecheckte Szenario aus `test_data/real/manifest.json` mit `[[partition]]`-Datei:
  - Die Szenariodatei mit `load_scenario` laden.
  - `build_expected(scenario, expected["c64"]["drive_status"], <c64-Partitionen aus expected.json>)` aufrufen und mit `stable_json_text` als Text ausgeben.
  - Prüfen, dass der Text byte-gleich zu `test_data/real/<name>.expected.json` ist.

  Der Test muss vor jeder Änderung bestehen. Er sichert research.md R5 ab. Weil `load_scenario` `tomllib` braucht, bekommt er dieselbe Markierung wie `test_all_scenario_files_load`: `@pytest.mark.skipif(sys.version_info < (3, 11), reason="Werkzeug benötigt Python ≥ 3.11")`.

**Checkpoint**: Die bisherigen Sollwerte sind als Referenz eingefroren.

---

## Phase 3: User Story 1 – Ein Szenario mit gelöschten Partitionen erzeugen (Priority: P1) 🎯 MVP

**Goal**: `build geloescht` führt Anlege- und Löschschritte mit HD-Tools aus und legt Abbild, Sollwerte und Manifesteintrag unter `test_data/real/` ab.

**Independent Test**: siehe quickstart.md C: zehn Schrittzeilen, `OK geloescht`, `c64.partitions` = 0, 1, 2, 4, 6 und `deleted` = 3, 5. Der zweite Lauf meldet `UNVERÄNDERT`.

### Tests for User Story 1 (zuerst schreiben, müssen fehlschlagen)

- [X] T003 [P] [US1] Tests für das Schrittformat in tests/test_vice_testdata_units.py:
  - Ein gültiges `[[step]]`-Szenario liefert `steps`, `partitions` (Endzustand in Anlegereihenfolge), `deleted` (aufsteigend, mit Namen) und `uses_steps = True`.
  - Beim Löschen setzt der Loader `name` aus dem Zustand.
  - Eine wiederverwendete Nummer taucht nicht in `deleted` auf.
  - Eine `[[partition]]`-Datei ergibt nur Anlegeschritte und `uses_steps = False`.
  - Für jede Zeile der Tabelle „Prüfung beim Laden“ in data-model.md ein Fall mit Datei, Feld `step[i]…` und Grund.
  - Ein Szenario mit `expect_beyond_end`, aber leerem Endzustand ist ein Fehler.
  - Die Tests bauen die Szenarien mit `scenario_from_dict` aus Dictionaries, ohne `tomllib`, und laufen damit auch unter Python 3.10.
  - Gilt für data-model.md `ScenarioStep.action`, `ScenarioStep.number`, `ScenarioStep.name`, `ScenarioStep.type`, `ScenarioStep.blocks`, `Scenario.steps`, `Scenario.partitions`, `Scenario.deleted`, `Scenario.uses_steps` und `DeletedEntry.name`.
- [X] T004 [P] [US1] Test in tests/test_vice_testdata_units.py: Bei `uses_steps` schreibt `build_expected` die Schlüssel `scenario_values.steps` (Löschschritte mit Namen, ohne leere `type`/`blocks`) und `scenario_values.deleted` (contracts/files.md). Ohne Schritte fehlen beide Schlüssel. `missing_or_extra` vergleicht mit dem Endzustand: Eine gelöschte Nummer in `$=P` gilt als „zusätzlich“ (FR-008).
- [X] T005 [P] [US1] Tests für das Löschen in HD-Tools in tests/test_vice_testdata_units.py, mit einer Ersatz-Session nach dem Muster von `test_hang_while_reading_the_table_raises_hang_error_before_any_input`:
  - `_used_steps(current, target, used)` zählt nur belegte Nummern, vorwärts und rückwärts.
  - Ohne Zeile der Auswahl innerhalb von `HANG_TIMEOUT` wirft `delete_partition` `HangError`, und getippt wurde nur `"5"`.
  - Weichen Nummer oder Name auf dem Bildschirm ab, tippt `delete_partition` `"N"` statt `"Y"` und wirft `HdToolsError` mit „nichts gelöscht“.
  - Im Erfolgsfall ist die Tastenfolge `5`, Blättertasten, `RETURN`, `Y`, Taste.

### Implementation for User Story 1

- [X] T006 [US1] `ScenarioStep`, `DeletedEntry` und das Laden von `[[step]]` in tools/vice_testdata/scenario.py.
  - Felder und Prüfregeln nach data-model.md `ScenarioStep.action`, `ScenarioStep.number`, `ScenarioStep.name`, `ScenarioStep.type` und `ScenarioStep.blocks`. Anlegeschritte prüft dieselbe Funktion wie `_partition`.
  - Die Schritte werden auf `used = {0}` abgespielt.
  - `Scenario` bekommt `steps`, `deleted` und `uses_steps` (data-model.md `Scenario.steps`, `Scenario.deleted`, `Scenario.uses_steps`, `DeletedEntry.number`, `DeletedEntry.name`).
  - `partitions` wird zum Endzustand (data-model.md `Scenario.partitions`).
  - `[[partition]]` und `[[step]]` zusammen sind ein Fehler.
  - `scenario_from_dict` bleibt ohne `tomllib`.
  - Danach müssen T002 und T003 bestehen.
- [X] T007 [US1] `build_expected` in tools/vice_testdata/expected.py: `steps` und `deleted` nur bei `scenario.uses_steps` ausgeben (research.md R5, contracts/files.md). `missing_or_extra` und die Abweichungsprüfung nutzen weiter `scenario.partitions`. Danach müssen T002 und T004 bestehen.
- [X] T008 [US1] `delete_partition(session, number, name, used)` und `_used_steps` in tools/vice_testdata/hdtools.py, nach research.md R2.
  - Ablauf: `5` → Zeile der Auswahl, mit `HANG_TIMEOUT` und `HangError` → im Warp-Modus Blättertasten nach `_used_steps`, in Echtzeit `_press_until` auf das Feld `number` → `RETURN` → Rückfrage abwarten → Nummer und Name prüfen, sonst `N` und `HdToolsError` → `Y` → „PARTITION DELETED.“ mit `DELETE_TIMEOUT` = 300 s → Taste → Hauptmenü.
  - Die Funktion gibt die Phasen `lesen`, `auswählen` und `löschen` zurück.
  - Das Zeilenmuster richtet sich nach dem Ergebnis von T001.
  - Danach muss T005 bestehen.
- [X] T009 [US1] Schrittablauf in tools/vice_testdata/build.py (data-model.md „Build-Ablauf“, research.md R3, R4).
  - `create_all` wird durch eine eigene, ohne VICE testbare Funktion `run_steps(steps, open_hdtools, out)` ersetzt. `open_hdtools` ist ein Kontextmanager, der VICE startet, den Konfigurationsmodus setzt und die Session liefert.
  - `pending` und `used` werden erst nach einem vollständig abgeschlossenen Schritt fortgeschrieben.
  - Bei `HangError` startet VICE neu, höchstens `MAX_HANG_RESTARTS`-mal, und derselbe Schritt läuft erneut.
  - Ausgabezeilen nach contracts/cli.md: „angelegt“ bzw. „gelöscht“, `[i/n]`, Dauer und Phasen.
  - Die Zusammenfassung lautet „n Partitionen angelegt“ ohne `uses_steps`, sonst „n Schritte ausgeführt“.
  - Läuft, sobald `scenario.steps` nicht leer ist.
- [X] T010 [US1] Rauchtest ohne neues Szenario: `python3 -u -m tools.vice_testdata build alle_typen` im Hintergrund. Erwartet wird `UNVERÄNDERT` (FR-002, FR-013), und `git status test_data/real/` zeigt keine Änderungen.
- [X] T011 [P] [US1] Szenario tools/vice_testdata/scenarios/geloescht.toml mit den zehn Schritten aus research.md R8 anlegen, Format nach contracts/files.md: 32 MiB, `expected_hints = []`, Beschreibung auf Deutsch. `test_all_scenario_files_load` muss bestehen.
- [X] T012 [US1] `python3 -u -m tools.vice_testdata build geloescht` im Hintergrund ausführen (quickstart.md C).
  - Prüfen: Dauer höchstens 2 min (SC-001), `c64.partitions` und `scenario_values.deleted` wie in quickstart.md C, keine `deviations`.
  - Weicht HD-Tools vom Vorversuch ab (Annahme in spec.md), das tatsächliche Ergebnis in research.md R8 festhalten und die Erwartungen anpassen.
  - Ein zweiter Lauf muss `UNVERÄNDERT` melden (FR-010).
  - Ergebnis: test_data/real/geloescht.dhd.xz, test_data/real/geloescht.expected.json und der Eintrag in test_data/real/manifest.json.

**Checkpoint**: Das Abbild `geloescht` ist eingecheckt. `pytest tests/test_real_images.py` läuft mit den allgemeinen Prüfungen auch für `geloescht`.

---

## Phase 4: User Story 2 – Die Auswertung an gelöschten Partitionen prüfen (Priority: P1)

**Goal**: Die Testsuite prüft am Abbild `geloescht`, dass die Anwendung gelöschte Partitionen und das Nachrücken richtig auswertet.

**Independent Test**: `.venv/bin/python -m pytest tests/test_real_images.py` läuft ohne VICE und besteht (quickstart.md A).

### Tests for User Story 2

Alle Prüfungen werden über die Szenarien parametrisiert, deren `expected.json` den Schlüssel `scenario_values.deleted` hat. Ist diese Liste leer, schlägt ein eigener Test fehl, damit die Prüfungen nicht stillschweigend entfallen. Die Rohbytes der Einträge kommen aus `read_partition_table(...).sectors[].raw_data` (research.md R6), die Tabelle wird wie in `tools/vice_testdata/evaluate.py` gelesen.

- [X] T013 [P] [US2] Test „Reste“ in tests/test_real_images.py: Jede Nummer aus `deleted` hat in der Tabelle das Typ-Byte `00`. Ihr Name (`decode_petascii` der Bytes 5–20) ist der aus `deleted`. Sie fehlt in `evaluate(...).partitions`. Gilt für FR-011 und US2 Szenario 2.
- [X] T014 [P] [US2] Test „Lage“ in tests/test_real_images.py:
  - Die belegten Partitionen außer 0, nach Start sortiert, liegen lückenlos: Die erste beginnt am Ende der Systempartition, jede weitere am Ende der vorigen.
  - `overlapping_pairs` ist leer.
  - Die Nummern und Namen aus `evaluate` entsprechen `c64.partitions`.

  Gilt für FR-011 und US2 Szenarien 1 und 3.
- [X] T015 [P] [US2] Test „Analyse-Log“ in tests/test_real_images.py:
  - Je Sektor der Tabelle steht im Log „n leere(r) Einträge in Sektor s übersprungen“. n ist 8 minus die Zahl der laut `c64.partitions` belegten Nummern in diesem Sektor.
  - Kein Eintrag „überschneiden sich“, kein Fehler, nur die Hinweise aus `expected_hints`.

  Gilt für FR-012 und US2 Szenario 4. Die Texte werden über `evaluate(...).log_entries` gesucht.
- [X] T016 [US2] Test SC-005 für `geloescht` in tests/test_real_images.py: Es gibt mindestens zwei Reste, und mindestens einer hat einen Start (Bytes 21–23), der innerhalb einer belegten Partition liegt (Start ≤ x < Start + Größe).
- [X] T017 [US2] `.venv/bin/python -m pytest tests/test_real_images.py tests/test_vice_testdata_units.py` ausführen.
  - Scheitert ein Test an der Auswertung der Anwendung, ist das ein Fehler der Auswertung und kein Fehler des Tests. Er wird als eigener Bugfix behandelt und nach CLAUDE.md mit dem Analyse-Log mitgezogen (`analysis_log.py`, `GLOSSARY`, `tests/test_analysis_log.py`, `evaluate.py`, `analyse()`), vorher mit dem Benutzer abgestimmt.
  - Sonst bleibt `src/` unverändert.

**Checkpoint**: US1 und US2 sind vollständig. Das echte Abbild mit gelöschten Partitionen ist erzeugt und geprüft.

---

## Phase 5: User Story 3 – Löschen zuverlässig und schnell genug (Priority: P2)

**Goal**: Fehler beim Löschen enden sauber mit Diagnose. Ein Hänger setzt beim richtigen Schritt wieder ein. `build --all` bleibt in der Zeitvorgabe und ist reproduzierbar.

**Independent Test**: `build --all` zweimal, beim zweiten Mal überall `UNVERÄNDERT` (quickstart.md D).

- [X] T018 [P] [US3] Test für `run_steps` in tests/test_vice_testdata_units.py, mit Ersatz für `open_hdtools` und gepatchten `hdtools.create_partition` und `hdtools.delete_partition`:
  - Ein `HangError` mitten in der Folge (einmal beim Anlegen, einmal beim Löschen) führt zu einem neuen `open_hdtools`. Danach geht es mit genau demselben Schritt weiter.
  - Jeder Schritt läuft genau einmal erfolgreich. `used` stimmt beim Aufruf mit dem erwarteten Zustand überein.
  - Mehr als `MAX_HANG_RESTARTS` Hänger brechen ab.
  - Andere Fehler (`HdToolsError`) brechen ohne Neustart ab.

  Gilt für FR-006.
- [X] T019 [US3] Fehlerfall von Hand nach quickstart.md E: in einer Arbeitskopie vorübergehend einen falschen Namen an `delete_partition` übergeben.
  - Erwartet: `FEHLER geloescht` mit `fehler.txt` (Bildschirmtext) und `fehler.png` im Diagnoseordner, `test_data/real/` unverändert (`git status`).
  - Die Änderung danach zurücknehmen.
- [X] T020 [US3] `time python3 -u -m tools.vice_testdata build --all` zweimal im Hintergrund (quickstart.md D).
  - Erwartet: höchstens 12 min (SC-002) und beim zweiten Lauf alle fünf Szenarien `UNVERÄNDERT` (SC-003, FR-013).
  - Laufzeiten notieren für T022.

**Checkpoint**: Alle Stories sind fertig.

---

## Phase 6: Polish & Cross-Cutting Concerns

- [X] T021 [P] tools/vice_testdata/README.md ergänzen (FR-014):
  - Schrittformat `[[step]]` mit Beispiel und Prüfregeln
  - Szenario `geloescht` in der Szenarioliste
  - Ablauf „Delete“ in HD-Tools (Blättern über belegte Nummern, Rückfrage, Nachrücken, Reste mit Typ `00`)
  - Neustart je Schritt
- [X] T022 [P] docs/OFFENE_PUNKTE.md aktualisieren:
  - Im Punkt „Weitere VICE-Szenarien für den Testdaten-Generator“ den Teil „gelöschte Partitionen und Lücken in der Nummerierung“ als erledigt vermerken (Spec 022), samt der Laufzeit von `build --all` aus T020. Die übrigen Teile bleiben offen.
  - Neu eintragen: Reste über mehrere Tabellensektoren als mögliches weiteres Szenario.
  - Neu eintragen: Reste in der Anwendung sichtbar machen, als eigenes Feature, das das Analyse-Log betrifft.
- [X] T023 Prüfen, dass unter `src/` nichts geändert wurde: `git diff --stat src/` ist leer, außer nach einem abgestimmten Bugfix aus T017. Im Repo dürfen keine persönlichen Pfade stehen (`grep -rn "/home/" tools/ test_data/real/ tests/`).
- [X] T024 Prüfabläufe A–D aus quickstart.md durchgehen und die vollständige Testsuite `.venv/bin/python -m pytest -rs` ausführen. Es dürfen keine zusätzlichen Skips auftreten (SC-004). Die Ergebnisse im Abschluss melden.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)**: T001 braucht nur VICE. Sein Ergebnis braucht erst T008.
- **Foundational (2)**: T002 muss vor T006 und T007 bestehen.
- **US1 (3)**:
  - T003, T004 und T005 kommen vor T006, T007 und T008.
  - T006 → T007.
  - T008 braucht T001.
  - T009 braucht T006 und T008.
  - T010 braucht T009.
  - T011 kann jederzeit nach T006 laufen.
  - T012 braucht T009, T010 und T011.
- **US2 (4)**: braucht das eingecheckte Abbild aus T012.
- **US3 (5)**: T018 kann direkt nach T009 laufen. T019 und T020 brauchen T012.
- **Polish (6)**: nach allen Stories. T022 braucht die Laufzeit aus T020.

### Within Each User Story

Zuerst die Tests (sie müssen fehlschlagen), dann die Umsetzung. Die Läufe mit VICE (T010, T012, T019, T020) kommen erst, wenn die betroffenen Module fertig sind. Sie laufen im Hintergrund mit `python3 -u`.

### Parallel Opportunities

- T001 (VICE-Probelauf im Hintergrund) kann parallel zu T002–T007 laufen.
- T003, T004 und T005 betreffen dieselbe Testdatei. Sie sind inhaltlich unabhängig, werden aber nacheinander geschrieben.
- T011 (TOML) kann parallel zu T008 und T009 entstehen.
- T013, T014 und T015 stehen in derselben Datei, sind inhaltlich unabhängig und werden nacheinander geschrieben.
- T018 kann parallel zu den VICE-Läufen T010 und T012 entstehen.
- T021 und T022 betreffen verschiedene Dateien.

## Parallel Example: User Story 1

```text
Hintergrund: T001 Probelauf Löschdialog (VICE)
Vordergrund: T002 → T003/T004/T005 → T006 → T007 → (T001 fertig) T008 → T009 → T011
Hintergrund: T010 build alle_typen → T012 build geloescht
```

## Implementation Strategy

### MVP

Phase 1 und 2, dann US1 bis T012. Damit liegt ein echtes, von HD-Tools erzeugtes Abbild mit gelöschten Partitionen vor, und die allgemeinen Prüfungen aus `test_real_images.py` laufen dafür schon.

### Incremental Delivery

1. MVP: Abbild `geloescht` (US1)
2. Gezielte Prüfungen der Reste, der Lage und des Logs (US2)
3. Neustart-Test, Fehlerfall, Gesamtlauf (US3)
4. README und offene Punkte (Polish)

## Notes

- Die Läufe mit VICE sind manuell auf dem Entwicklerrechner auszuführen. Sie gehören nie in pytest oder CI.
- Committet wird nur auf ausdrücklichen Wunsch. Gepusht wird nie.
- Wegwerfskripte (T001) liegen im Scratchpad, nicht im Repo.
