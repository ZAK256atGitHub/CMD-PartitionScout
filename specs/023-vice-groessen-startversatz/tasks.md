---

description: "Task list for feature 023"
---

# Tasks: Plattengrößen, Startversatz und Reste in Folgesektoren im Testdaten-Generator

**Input**: Design documents from `/specs/023-vice-groessen-startversatz/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/files.md, quickstart.md

**Tests**: Ja. FR-004, FR-006, FR-010, FR-012 und FR-016 verlangen automatische Tests.

- Alles, was ohne VICE läuft, bekommt pytest-Tests: Prüfregeln für `start_block`, Sollwerte, Tastenfolge der Installation.
- Die Läufe mit VICE werden manuell nach quickstart.md geprüft, wie in Spec 021/022.

**Organization**: Die Aufgaben sind nach User Story gruppiert. Reihenfolge nach plan.md: Grundlagen (Startblock im Modell und in der Installation) blockieren US2. Alle Stories hängen von Phase 2 ab. Abweichend von den Prioritäten kommt US2 vor US1, weil sie die einzige Codeänderung am Werkzeug enthält (plan.md, Umsetzungsreihenfolge).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: kann parallel laufen (andere Datei, keine offene Abhängigkeit)
- **[Story]**: zugehörige User Story (US1–US3)

---

## Phase 1: Setup

**Purpose**: Ausgangswerte festhalten, bevor sich etwas ändert

- [X] T001 Laufzeit der Testsuite messen (research.md R7): `.venv/bin/python -m pytest -q --durations=10` ausführen, Gesamtdauer und die zehn langsamsten Tests als Nachtrag unter R7 in specs/023-vice-groessen-startversatz/research.md festhalten.

---

## Phase 2: Foundational (blockiert alle Stories)

**Purpose**: Startblock im Szenariomodell, in den Sollwerten und in der Installation; bisherige Szenarien bleiben byte-gleich (FR-015)

### Tests (zuerst schreiben, müssen fehlschlagen)

- [X] T002 [P] Tests für die Prüfregeln von `start_block` in tests/test_vice_testdata_units.py, nach dem Muster von `test_invalid_scenario_names_file_and_field` (parametrisiert, prüft Datei, Feld und Grund), für data-model.md `Scenario.start_block` und `Scenario.disk_blocks`:
  - gültig: kein Schlüssel (→ `install_start_block == 384`), `0`, `128`, `4096`, `32640` bei 256 MiB.
  - ungültig mit Feld `start_block`: `"384"` (Text), `True`, `100` (kein Vielfaches von 128), `-128`, `32768`, `2176` bei 2 MiB (4096 Blöcke − 2048 = 2048 < 2176).
  - ungültig mit Feld `image_size`: `image_size = "1 MiB"` ohne `disk_size` und ohne `start_block` (Vorgabe 384 passt nicht; FR-003a). Eine Obergrenze der Plattengröße wird nicht geprüft.
  - gültig: `image_size = "1 MiB"`, `disk_size = "8 MiB"` ohne `start_block` (wie `hinter_dateiende`; `disk_blocks` nimmt `disk_size`).
  - `start_block` ist mit `[[step]]` kombinierbar.
- [X] T003 [P] Test in tests/test_vice_testdata_units.py: `build_expected` schreibt `scenario_values.start_block` nur, wenn das Szenario `start_block` nennt (data-model.md, Abschnitt „Sollwerte“; contracts/files.md). Mit `start_block = 0` steht der Schlüssel mit Wert 0 drin, ohne Schlüssel fehlt er. Der vorhandene `test_build_expected_reproduces_checked_in_values` sichert die bisherigen Dateien ab und muss weiter bestehen.
- [X] T004 [P] Tests für `install_dos` mit Ersatz-Session in tests/test_vice_testdata_units.py, nach dem Muster von `_DeleteSession`: eine Klasse `_CreateSysSession`, die die Bildschirme von `create sys` nachbildet (research.md R1: „PRESS <RETURN>“, „SYSTEM STARTING BLOCK = <n>“ mit „RETURN TO ACCEPT“, `+` mit Umlauf auf 0 bei `so = 256` oder `so*128 > tb − 2048`, `-` bis 0, „CLEAR AREA BELOW SYSTEM?“ nur bei `so ≠ 0`, „PRESS RESET ON HD“). `_load_program` per `monkeypatch` überspringen. Fälle:
  - `start_block = 384`: getippt wird genau `RUN\r`, `\r`, `\r`, `Y` wie bisher, kein `+`/`-`.
  - `start_block = 0`: dreimal `-` einzeln, dann `\r`, kein `Y`.
  - `start_block = 4096`: 29-mal `+` einzeln, dann `\r`, `Y`.
  - Jede Taste wird erst getippt, nachdem der vorige Wert auf dem Bildschirm steht (die Ersatz-Session meldet einen Fehler, wenn zwei `+`/`-` in einem `type`-Aufruf kommen).

### Umsetzung

- [X] T005 `start_block` in tools/vice_testdata/scenario.py umsetzen: Feld data-model.md `Scenario.start_block`, Properties `Scenario.install_start_block` und `Scenario.disk_blocks`, Schlüssel `start_block` in `scenario_from_dict` zulassen (beide Formate, `[[partition]]` und `[[step]]`) und nach data-model.md, Abschnitt „Prüfung beim Laden“, prüfen. Ohne `tomllib`. Modul-Docstring um Spec 023 ergänzen. T002 besteht.
- [X] T006 [P] `scenario_values.start_block` in tools/vice_testdata/expected.py ergänzen, nur bei gesetztem `Scenario.start_block` (data-model.md, Abschnitt „Sollwerte“; research.md R4). T003 und `test_build_expected_reproduces_checked_in_values` bestehen.
- [X] T007 `install_dos(session, start_block=384)` in tools/vice_testdata/hdtools.py nach data-model.md, Abschnitt „Installation“, umsetzen: nach „RETURN TO ACCEPT“ je eine Taste `+` oder `-`, dann auf `SYSTEM STARTING BLOCK = <wert>` warten (Leerzeichen um die Zahl tolerant prüfen, BASIC druckt ein Leerzeichen vor positiven Zahlen), bis der Zielwert steht; RETURN; „CLEAR AREA BELOW SYSTEM?“ + `Y` nur bei `start_block ≠ 0`; dann „PRESS RESET ON HD“. Wartezeiten wie bisher benannt. T004 besteht.
- [X] T008 Startblock in tools/vice_testdata/build.py an `install_dos` weiterreichen (`scenario.install_start_block`). Die Fortschrittszeile lautet bei gesetztem `start_block` „HD-DOS installiert, Startblock <n>“, sonst unverändert „HD-DOS installiert“ (contracts/files.md, „Fortschrittszeile von `build`“).
- [X] T009 Rauchtest mit VICE (quickstart.md D): `python3 -u -m tools.vice_testdata build leer` im Hintergrund, Ergebnis `UNVERÄNDERT`. Danach nur selbst gestartete Prozesse beenden.

**Checkpoint**: Startblock einstellbar, bisherige Szenarien unverändert, gesamte Testsuite grün.

---

## Phase 3: User Story 2 – Abbilder mit anderem Startversatz X (Priority: P1)

**Goal**: echte Abbilder mit X = 0 und X = 4096; die Anwendung findet die Signatur genau dort.

**Independent Test**: quickstart.md C für `start_null` und `start_hoch`, danach `pytest tests/test_real_images.py`.

### Tests (zuerst schreiben)

- [X] T010 [P] [US2] Test in tests/test_real_images.py, parametrisiert über alle Szenarien: `evaluate(image.path).x_blocks` ist gleich `expected["scenario_values"].get("start_block", 384)` (FR-010). Ein weiterer Test für alle Szenarien mit `start_block` prüft, dass das Analyse-Log aus `evaluate` den Signaturfund bei genau diesem X nennt (Text mit „X = <wert>“, research.md R8), dass ein Szenario mit `start_block = 0` und eines mit `start_block > 384` eingecheckt sind (SC-003), und dass `c64.drive_status` in den Sollwerten dieser Szenarien mit `73, CMD HD DOS` beginnt, das Laufwerk nach der Installation also mit HD-DOS gebootet hat (FR-007). Vor T013 schlägt der zweite Test fehl.

### Umsetzung

- [X] T011 [P] [US2] Szenario tools/vice_testdata/scenarios/start_null.toml anlegen (data-model.md, Abschnitt „Neue Szenarien“; research.md R5): 32 MiB, `start_block = 0`, `[[partition]]` 1541, 1571, 1581, Native 512, 81-C mit eigenen Namen, `expected_hints = []`.
- [X] T012 [P] [US2] Szenario tools/vice_testdata/scenarios/start_hoch.toml anlegen: wie `start_null`, aber `start_block = 4096`.
- [X] T013 [US2] Beide Szenarien mit VICE erzeugen (quickstart.md C), je einen zweiten Lauf mit `UNVERÄNDERT`. Dauer je Szenario notieren. Ergebnis: `test_data/real/start_null.dhd.xz`, `start_hoch.dhd.xz`, die `expected.json` und Manifesteinträge. T010 und die allgemeinen Tests in tests/test_real_images.py bestehen.
  - Falls die Anwendung die Signatur nicht oder falsch findet: nicht das Szenario anpassen, sondern als eigenen Bugfix behandeln (plan.md, Constitution Check; Analyse-Log mitziehen).

**Checkpoint**: X = 0, 384 und 4096 an echten Abbildern geprüft.

---

## Phase 4: User Story 1 – Abbilder mit verschiedenen Plattengrößen (Priority: P1)

**Goal**: echte Abbilder mit 2 MiB und 256 MiB; Laufwerkstabelle, verfügbares Ende und Aufteilung stimmen.

**Independent Test**: quickstart.md C für `klein` und `gross`, danach `pytest tests/test_real_images.py`.

### Tests (zuerst schreiben)

- [X] T014 [P] [US1] Test in tests/test_real_images.py, parametrisiert über alle Szenarien ohne `disk_size` (aus der Szenariodatei bzw. Manifest `size_bytes`): Nach dem Muster von `test_real_hinter_dateiende_layout` in tests/test_disk_set.py `read_drive_map`, `find_lun_files`, `build_disk_layouts` und `read_partition_table` aufrufen; den Basisoffset mit `start_block` aus den Sollwerten berechnen, nicht mit fest 384. Prüfen: genau ein Laufwerk; `available_end_blocks(build_disk_layouts(files, drive_map))` ist gleich `size_bytes // 512`; bei keiner Partition ist `extends_beyond_file_end` gesetzt; `overlapping_pairs(result.partitions)` aus `cmd_partitionscout.partition_table` ist leer (FR-004).
- [X] T015 [P] [US1] Test in tests/test_real_images.py: Unter den eingecheckten Abbildern gibt es eines mit höchstens 2 MiB und eines mit mindestens 256 MiB (SC-003, Klärung in spec.md). Beim großen beginnt mindestens eine Partition bei einem Block ≥ 65536 (über 32 MiB, FR-003) und wird mit diesem Start ausgewertet.

### Umsetzung

- [X] T016 [P] [US1] Szenario tools/vice_testdata/scenarios/klein.toml anlegen (research.md R2): `image_size = "2 MiB"`, ohne `start_block`, `[[partition]]` 1541, 1581, Native 256.
- [X] T017 [P] [US1] Szenario tools/vice_testdata/scenarios/gross.toml anlegen (research.md R2, R3): `image_size = "256 MiB"`, ohne `start_block`, vier Native-Partitionen mit `blocks = 32768`, danach 1541, 1581, Native 256.
- [X] T018 [US1] Beide Szenarien mit VICE erzeugen, je einen zweiten Lauf mit `UNVERÄNDERT`. Festhalten als Nachtrag unter R3 und R7 in specs/023-vice-groessen-startversatz/research.md: Dauer je Szenario, Dauer des Größenfelds bei 32768 Blöcken, Größe von `gross.dhd.xz` (höchstens 1 MiB, SC-005).
  - Dauert das Größenfeld zu lange oder nimmt HD-Tools 32768 Blöcke nicht an: `gross.toml` auf mehr kleinere Native-Partitionen umstellen, Start > 32 MiB bleibt Pflicht (research.md R3).
  - Lehnt HD-Tools in `klein` eine Partition wegen Platzmangels ab: Partitionen verkleinern, nicht still weglassen (spec.md, Edge Cases).
- [X] T019 [US1] Laufzeit der Testsuite erneut messen, auf demselben Rechner und mit demselben Befehl wie in T001, und vergleichen (SC-004). Liegt der Zuwachs über 30 s: `real_image` in tests/conftest.py so umbauen, dass jedes Szenario nur einmal je Testlauf entpackt wird (`tmp_path_factory`, sitzungsweit, Rückgabe nur lesend genutzt; research.md R7). Ergebnis als Nachtrag unter R7 festhalten.

**Checkpoint**: Plattengrößen 1, 2, 8, 32 und 256 MiB an echten Abbildern geprüft.

---

## Phase 5: User Story 3 – Reste in Folgesektoren der Partitionstabelle (Priority: P2)

**Goal**: echtes Abbild mit Resten in Sektor 1 (gemischt) und Sektor 2 (nur Reste); die Zählung im Analyse-Log stimmt.

**Independent Test**: quickstart.md C für `folgesektoren`, danach `pytest tests/test_real_images.py`.

### Tests (zuerst schreiben)

- [X] T020 [P] [US3] Test in tests/test_real_images.py: Unter den Szenarien mit `deleted` gibt es eines mit Resten in mindestens zwei Folgesektoren (Nummern ≥ 8, Sektor = Nummer // 8), davon mindestens ein Folgesektor ohne belegte Einträge laut `c64.partitions` und mindestens einer mit belegten Einträgen (FR-011, SC-006). Die Zählung je Sektor prüft der vorhandene `test_log_counts_deleted_entries_as_empty_entries` automatisch mit (FR-012).
- [X] T021 [P] [US3] Hilfstest in tests/test_vice_testdata_units.py: Die Schritte von `folgesektoren` (research.md R6) ergeben nach dem Laden belegte Nummern 1, 9, 11 und Reste 10, 17, 18, 20.

### Umsetzung

- [X] T022 [US3] Szenario tools/vice_testdata/scenarios/folgesektoren.toml anlegen, mit den Schritten aus research.md R6 (anlegen 1, 9, 10, 17, 18, 20; löschen 10, 17, 18, 20; anlegen 11), 32 MiB, ohne `start_block`. T021 besteht.
- [X] T023 [US3] Szenario mit VICE erzeugen, zweiter Lauf `UNVERÄNDERT`, Dauer notieren. T020 und die vorhandenen Tests für Szenarien mit `deleted` bestehen.

**Checkpoint**: Zählung der leeren Einträge an echten Abbildern für die Sektoren 0, 1 und 2 geprüft.

---

## Phase 6: Polish & Cross-Cutting Concerns

- [X] T024 Gesamtprüfung (FR-015, SC-002): `build alle_typen` und `build geloescht` mit `UNVERÄNDERT`; volle Testsuite `.venv/bin/python -m pytest -rs` ohne zusätzliche Skips.
- [X] T025 [P] tools/vice_testdata/README.md ergänzen (FR-017): Schlüssel `start_block` mit zulässigen Werten und Herkunft aus `create sys` (research.md R1), zulässige Plattengrößen (research.md R2), die fünf neuen Szenarien in der Szenarioliste, gemessene Dauern.
- [X] T026 [P] docs/OFFENE_PUNKTE.md aktualisieren (FR-017): im Punkt „Weitere VICE-Szenarien“ Plattengrößen und Startversatz durchstreichen und mit Datum und Spec 023 als erledigt vermerken, offen bleiben mehrere LUNs/IDs mit Löschfehler; Punkt „Reste über mehrere Sektoren“ abhaken. Neue Folgepunkte eintragen (plan.md, Constitution Check): Startblock an der Obergrenze 32640, Abbild mit alter Signatur unterhalb eines neu installierten Systems („clear area“ mit `N`).
- [X] T027 Analyse-Log abschließend prüfen (CLAUDE.md, Spec 017): bestätigen, dass `src/` unverändert ist (`git diff --stat src/`); falls ein Bugfix nötig war, sind `analysis_log.py`, `GLOSSARY`, `tools/vice_testdata/evaluate.py` und `analyse()` in tests/test_analysis_log.py mitgezogen.

---

## Dependencies & Execution Order

- **Phase 1** → **Phase 2** → Stories.
- **US2 (Phase 3)** braucht T005–T009 vollständig.
- **Alle Stories** hängen von der ganzen Phase 2 ab (T009 setzt T005, T007 und T008 voraus). Nach Phase 2 können US2, US1 und US3 in beliebiger Reihenfolge laufen. VICE-Läufe (T013, T018, T023) nacheinander, nicht parallel.
- **T019** nach T018, weil erst dann das große Abbild eingecheckt ist.
- **Phase 6** nach allen Stories.

### Parallel Opportunities

- Phase 2: T002, T003, T004 (gleiche Testdatei, aber unabhängige Abschnitte; nacheinander einfügen, wenn ein Werkzeug Dateikonflikte meldet); T006 parallel zu T005.
- US2: T010, T011, T012.
- US1: T014, T015, T016, T017.
- US3: T020, T021.
- Phase 6: T025, T026.

## Parallel Example: User Story 1

```text
T014 Test Plattengröße in tests/test_real_images.py
T016 Szenario klein.toml
T017 Szenario gross.toml
```

## Implementation Strategy

1. **MVP**: Phase 1–3 (Startblock + `start_null`/`start_hoch`). Danach ist die einzige Codeänderung am Werkzeug fertig und geprüft.
2. **Inkrement 2**: Phase 4 (Plattengrößen), inklusive Laufzeitmessung der Tests.
3. **Inkrement 3**: Phase 5 (Folgesektoren), nur Szenariodatei und ein Test.
4. **Abschluss**: Phase 6.
