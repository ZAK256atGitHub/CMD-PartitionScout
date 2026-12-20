---

description: "Task list for feature 024"
---

# Tasks: Mehrere SCSI-Laufwerke (IDs/LUNs) im Testdaten-Generator

**Input**: Design documents from `/specs/024-vice-mehrere-luns/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/files.md, quickstart.md

**Tests**: Ja. FR-013 bis FR-016 verlangen automatische Tests.

- Alles, was ohne VICE läuft, bekommt pytest-Tests: `[[drive]]`, Manifest mit `lun_files`, Sollwerte, Lesen der Tabelle von „add drive“, Entpacken mehrerer Dateien.
- Die Läufe mit VICE werden manuell nach quickstart.md geprüft, wie in Spec 021–023.

**Organization**: US1 (Vorversuch) blockiert alles. Danach Phase „Grundlagen“ für die Ablage mehrerer Dateien und „add drive“. US2, US3 und US4 nutzen die Grundlagen; US3 baut auf den Laufwerken von US2 auf, US4 ist unabhängig von US3.

**Rückfallregel (FR-002)**: Ergibt T001/T002, dass mehrere Laufwerke in VICE nicht entstehen, werden nur T003 und T037 ausgeführt, alle anderen Aufgaben entfallen. Ergibt sich, dass HD-Tools keine Partitionen auf weitere Laufwerke legt, entfallen US3 (T023–T026) und in US2 und US4 die Partition über die Grenze; das wird in T003 festgehalten.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: kann parallel laufen (andere Datei, keine offene Abhängigkeit)
- **[Story]**: zugehörige User Story (US1–US4)

---

## Phase 1: User Story 1 – Klären, wie mehrere Laufwerke entstehen (Priority: P1) 🎯 MVP

**Goal**: belegt, ob und wie „add drive“ in VICE Laufwerke einträgt, ob die Reihenfolge steuerbar ist und ob HD-Tools Partitionen über Laufwerksgrenzen legt.

**Independent Test**: quickstart.md A; Ergebnis als Nachtrag in research.md.

- [X] T001 [US1] Vorversuch „add drive“ (quickstart.md A, Schritte 1–4; research.md R1, R2). Wegwerfskript unter dem Scratchpad, nicht im Repo, mit den Bausteinen aus `tools/vice_testdata/` (`ViceSession`, `install_dos`, `enter_config_mode`):
  - 4-MiB-DHD-Datei, HD-DOS installieren.
  - `.s10` (3 MiB) neben die DHD-Datei legen, frisches VICE im Konfigurationsmodus, `ADD DRIVE` von Gerät 9 laden, `RUN`. Jeden Bildschirm festhalten (Text und Foto): Hinweis Konfigurationsmodus, „ADD OR REMOVE DRIVE (A/R)“, Suche, „DRIVE FOUND“, „ADD DRIVE TO SYSTEM (Y/N)“, Tabelle danach.
  - `.s01` (2 MiB) dazulegen, wiederholen. Prüfen, dass nur `0 1` gefunden wird und die Tabelle `0 0`, `1 0`, `0 1` zeigt.
  - `evaluate` auf den Satz: drei Laufwerke mit Startblöcken 0, 8192, 14336; Laufwerkstabelle bei `X·512 + $500`.
  - VICE im Hintergrund mit `python3 -u`, danach nur selbst gestartete Prozesse beenden.
- [X] T002 [US1] Vorversuch Partitionen (quickstart.md A, Schritt 5; research.md R3) auf dem Satz aus T001: mit HD-Tools eine Native-Partition mit 16384 Blöcken anlegen (über das Ende von Laufwerk 0), eine 1581 und eine 1541; `$=P` und `evaluate` festhalten. Dann die erste Partition löschen und festhalten, was in Partitionstabelle und Laufwerkstabelle passiert (research.md R8).
- [X] T003 [US1] Ergebnis von T001/T002 als Nachtrag unter R1–R3 und R8 in specs/024-vice-mehrere-luns/research.md und als Stand im Punkt „Weitere VICE-Szenarien“ in docs/OFFENE_PUNKTE.md eintragen. Entscheidung nach der Rückfallregel festhalten. Passt das Verhalten von „add drive“ nicht zu data-model.md (Abschnitt „Laufwerke eintragen“), data-model.md vor Phase 2 anpassen.

**Checkpoint**: Umfang steht fest.

---

## Phase 2: Foundational (blockiert US2–US4)

**Purpose**: Szenarien mit Laufwerken, Ablage mehrerer Dateien, Sollwerte und „add drive“; bisherige Szenarien bleiben byte-gleich (FR-009)

### Tests (zuerst schreiben, müssen fehlschlagen)

- [X] T004 [P] Tests für `[[drive]]` in tests/test_vice_testdata_units.py nach dem Muster von `test_invalid_start_block_names_file_field_and_reason` (data-model.md `ScenarioDrive.scsi_id`, `ScenarioDrive.lun`, `ScenarioDrive.size_bytes`, `ScenarioDrive.in_table`, `Scenario.drives`, Abschnitt „Prüfung beim Laden“): gültig mit zwei Laufwerken (Reihenfolge bleibt erhalten, `in_table` Vorgabe true, `file_suffix` = `s10`); ungültig je Regel der Tabelle mit Feld und Grund; Kombination mit `[[step]]` und `start_block`; 54 weitere Laufwerke mit `in_table` gültig, 55 ungültig.
- [X] T005 [P] Tests für das Manifest in tests/test_vice_testdata_units.py (data-model.md `ManifestEntry.lun_files`, `LunFileEntry.image`, `LunFileEntry.size_bytes`, `LunFileEntry.sha256_raw`, `LunFileEntry.sha256_scrubbed`): Rundreise mit `lun_files` byte-gleich; Eintrag ohne LUN-Dateien schreibt keinen Schlüssel `lun_files`; der vorhandene `test_manifest_round_trip_is_byte_identical` besteht weiter; `verify_entry` prüft auch Größe und Prüfsumme jeder LUN-Datei.
- [X] T006 [P] Tests für die Sollwerte in tests/test_vice_testdata_units.py: `build_expected` mit Laufwerken schreibt `c64.drives` und `scenario_values.drives` (contracts/files.md, „Sollwerte“); ohne Laufwerke fehlen beide Schlüssel; eine abweichende Reihenfolge in `c64.drives` erscheint unter `deviations`. Der vorhandene `test_build_expected_reproduces_checked_in_values` besteht weiter.
- [X] T007 [P] Tests für `parse_drive_table` und `add_drive` in tests/test_vice_testdata_units.py mit einer Ersatz-Session `_AddDriveSession` nach dem Muster von `_CreateSysSession`, gestützt auf die in T001 festgehaltenen Bildschirme (data-model.md, Abschnitt „Laufwerke eintragen“): Tabelle mit 3 Laufwerken und mit 55 Laufwerken (alle vier Spalten) richtig gelesen; `add_drive` tippt `RETURN`, `A`+RETURN, `Y`+RETURN und gibt die Tabelle zurück; findet „add drive“ eine andere ID/LUN als erwartet, antwortet es `N` und wirft `HdToolsError`; „NO NEW DRIVES FOUND“ wirft `HdToolsError`.
- [X] T008 [P] Tests für das Entpacken mehrerer Dateien in tests/test_real_images.py mit einem kleinen künstlichen Satz in `tmp_path` (eigenes Mini-Manifest über `monkeypatch` auf `real_images.REAL_DIR`/`MANIFEST`): `unpack` legt `<name>.dhd` und `<name>.s<ID><LUN>` in denselben Ordner, prüft jede Prüfsumme (falsche Prüfsumme einer LUN-Datei → Fehler) und schreibt sparse; der vorhandene `test_unpack_writes_large_images_sparse` besteht weiter.

### Umsetzung

- [X] T009 `ScenarioDrive` und `Scenario.drives` in tools/vice_testdata/scenario.py umsetzen (data-model.md `ScenarioDrive.scsi_id`, `ScenarioDrive.lun`, `ScenarioDrive.size_bytes`, `ScenarioDrive.in_table`, `ScenarioDrive.file_suffix`, `Scenario.drives`; Prüfregeln aus „Prüfung beim Laden“), Schlüssel `drive` in `scenario_from_dict` zulassen, ohne `tomllib`. T004 besteht.
- [X] T010 [P] `LunFileEntry` und `ManifestEntry.lun_files` in tools/vice_testdata/manifest.py umsetzen (data-model.md, Abschnitt „Manifest“; contracts/files.md): Laden, Schreiben nur bei nicht leerer Liste, `verify_entry` für alle Dateien (LUN-Dateien müssen vollständig genullt sein). T005 besteht.
- [X] T011 [P] `c64.drives`, `scenario_values.drives` und die Abweichung der Reihenfolge in tools/vice_testdata/expected.py umsetzen (data-model.md, Abschnitt „Sollwerte“). `build_expected` bekommt die gelesene Tabelle als optionalen Parameter. T006 besteht.
- [X] T012 `parse_drive_table(screen)` und `add_drive(session, drive)` in tools/vice_testdata/hdtools.py umsetzen (data-model.md, Abschnitt „Laufwerke eintragen“; research.md R1), mit benannten Wartezeiten wie bei `install_dos`. T007 besteht.
- [X] T013 `unpack` in tests/real_images.py auf mehrere Dateien erweitern: DHD-Datei und `lun_files` stromweise mit `lzma.LZMADecompressor` in Blöcken dekomprimieren, SHA-256 dabei berechnen, sparse schreiben, Namen `<name>.s<ID><LUN>` (research.md R6). T008 besteht.
- [X] T014 `real_image` in tests/conftest.py für große Sätze sitzungsweit machen (research.md R6, plan.md Complexity Tracking): Szenarien mit `lun_files` oder ab 256 MiB werden je Testlauf einmal mit `tmp_path_factory` entpackt, alle übrigen weiter je Test nach `tmp_path`. Rückgabe nur lesend. Weil die Anwendung beim Öffnen die DHD-Datei und alle LUN-Dateien sperrt (`project_file.py`), müssen Tests, die einen sitzungsweiten Satz im Hauptfenster öffnen, ihn mit `_close` wieder freigeben; ein Test in tests/test_real_images.py öffnet und schließt `viele_luns` zweimal hintereinander mit `ProjectFileManager` und prüft, dass beide Male `LockResult.SUCCESS` kommt. Zeigt T033, dass Entpacken je Test die Grenzen von SC-006 einhält, darf das sitzungsweite Entpacken entfallen. Alle Tests in tests/ bestehen weiter, auch in geänderter Reihenfolge: einmal `pytest tests/test_main_window.py tests/test_real_images.py` und einmal umgekehrt ausführen.
- [X] T015 tools/vice_testdata/build.py erweitern (data-model.md, Abschnitt „Ablauf“): LUN-Dateien sparse im Nebenordner `luns/` des Arbeitsordners anlegen; nach der Installation je Laufwerk mit `in_table` in Szenarioreihenfolge die Datei neben die DHD-Datei legen, frisches VICE im Konfigurationsmodus, `add_drive`, Fortschrittszeile nach contracts/files.md; Tabelle des letzten Durchgangs an `build_expected` geben; danach Dateien mit `in_table = false` dazulegen; Partitionsschritte wie bisher; alle LUN-Dateien vollständig nullen, einzeln als `<name>.s<ID><LUN>.xz` ablegen, `lun_files` ins Manifest; Vergleich der Auswertung vor/nach über den ganzen Satz (research.md R7). Neustart nach Hänger: Durchgänge zählen wie Schritte, kein Laufwerk doppelt.
- [X] T016 Rauchtest mit VICE (quickstart.md D): `build leer` und `build geloescht` mit `UNVERÄNDERT`, Manifesteinträge byte-gleich. Danach nur selbst gestartete Prozesse beenden.

**Checkpoint**: Werkzeug kann Laufwerke eintragen und mehrteilige Sätze ablegen; bisherige Szenarien unverändert; gesamte Testsuite grün.

---

## Phase 3: User Story 2 – Partitionen über mehrere Laufwerke (Priority: P1)

**Goal**: echtes Abbild mit zwei weiteren Laufwerken in gemischter Reihenfolge und einer Partition über die Grenze.

**Independent Test**: quickstart.md C für `luns_grenze`, danach `pytest tests/test_real_images.py`.

### Tests (zuerst schreiben)

- [X] T017 [P] [US2] Tests in tests/test_real_images.py, parametrisiert über alle Szenarien mit `c64.drives`: Laufwerke aus `evaluate(...).disks` mit ID und LUN wie `c64.drives` (Menge) und Startblöcken, die sich aus der Tabellenreihenfolge und den Größen aus `scenario_values.drives` ergeben; LUN-Dateien mit `in_table = false` haben den Hinweis „nicht in Laufwerkstabelle“; alle anderen keinen Hinweis außer den erwarteten (FR-013). Jeder Hinweis eines Laufwerks erscheint auch als Eintrag in `evaluate(...).log_entries` (FR-016, nach dem Muster des Abdeckungstests in tests/test_analysis_log.py).
- [X] T018 [P] [US2] Test in tests/test_real_images.py: In mindestens einem Szenario mit Laufwerken reicht eine Partition über eine Laufwerksgrenze; `split_partitions` teilt sie in zwei Teile mit `part_count == 2` auf zwei verschiedenen Laufwerken; das Analyse-Log nennt diese Aufteilung (Eintrag mit beiden Teilen bzw. Laufwerken, Text aus `analysis_log.py` übernehmen) und enthält keine Fehler und nur die erwarteten Hinweise (FR-013, FR-016, SC-003).
- [X] T019 [P] [US2] Test „Datei fehlt“ in tests/test_real_images.py: den entpackten Satz von `luns_grenze` ohne eine LUN-Datei in den eigenen `tmp_path` kopieren; `evaluate` zeigt das Laufwerk mit dem Hinweis für eine fehlende Datei (spec.md, Edge Cases).
- [X] T020 [P] [US2] Fixture-Abgleich in tests/test_real_images.py (FR-015, research.md R9): Laufwerkstabelle, Signatur und Tabellenzeiger aus `luns_grenze` mit dem vergleichen, was `tests/lun_fixtures.build_dhd` für dieselben Laufwerke (`drive_map` mit ID, LUN und Startblock aus `c64.drives`) schreibt: gleiche Bytes im Bereich `$500–$5FF` relativ zu X außer den Feldern, die nur HD-DOS setzt; diese Ausnahmen im Test benennen. Anhaltspunkt: `create sys` v1.12, Zeilen 1470–1540, schreibt ab Byte 224 der Laufwerkstabelle 32 Byte Kopf mit Kennung „cmd hd“ und Maschinencode, also ab `$5E0` (darin Tabellenzeiger `$5E6` und Signatur `$5F0`); was davon das Fixture nachbildet, legt der Test fest. Abweichungen im Fixture beheben oder als offenen Punkt eintragen.

### Umsetzung

- [X] T021 [US2] Szenario tools/vice_testdata/scenarios/luns_grenze.toml anlegen (research.md R4, contracts/files.md): DHD 4 MiB, `[[drive]]` ID 1/LUN 0 3 MiB, dann ID 0/LUN 1 2 MiB; Partitionen `GRENZE` Native 16384 Blöcke (über die Grenze 8192), `D81` 1581, `ZWEITE` Native 8192 Blöcke (über die Grenze 14336 von `.s10` auf `.s01`), `D41` 1541 auf `.s01` (research.md, Nachtrag R4).
- [X] T022 [US2] `luns_grenze` mit VICE erzeugen, zweiter Lauf `UNVERÄNDERT`, Dauer und Dateigrößen notieren (SC-004, SC-005). T017–T020 und die allgemeinen Tests bestehen. Fehler der Auswertung → eigener Bugfix mit Analyse-Log (plan.md, Constitution Check).

**Checkpoint**: Aufteilung über Laufwerksgrenzen an einem echten Abbild geprüft.

---

## Phase 4: User Story 3 – Löschfehler über mehrere Laufwerke (Priority: P2)

**Goal**: echtes Abbild nach dem Löschen vor Partitionen auf anderen Laufwerken; die Anwendung wertet es ohne Absturz und mit nachvollziehbaren Hinweisen aus.

**Independent Test**: quickstart.md C für `luns_loeschen`, danach `pytest tests/test_real_images.py`.

- [X] T023 [P] [US3] Test in tests/test_real_images.py für `luns_loeschen`: Partitionsliste wie `$=P`, keine Fehler im Analyse-Log, genau die erwarteten Hinweise; ist eine Partition nach dem Löschen über eine Laufwerksgrenze nachgerückt, wird sie aufgeteilt (FR-012, FR-013).
- [X] T024 [US3] Szenario tools/vice_testdata/scenarios/luns_loeschen.toml anlegen: Laufwerke wie `luns_grenze`, `[[step]]`: `GRENZE` Native 16384 (über die Grenze 8192), `D81`, `D41` (beide auf `.s10`), `GRENZE` löschen (rückt `D81`/`D41` von `.s10` in die DHD-Datei), danach `NEU` Native 16384 als Nummer 4 (wieder über die Grenze). Der erste Plan (kleine erste Partition löschen) wird wegen des Löschfehlers zu `luns_loeschfehler` (T039; research.md Nachtrag R8).
- [X] T025 [US3] `luns_loeschen` mit VICE erzeugen. Zeigt der erste Lauf Auffälligkeiten (Überlappung, Partition hinter dem Ende), sie als `expected_hints` in luns_loeschen.toml eintragen und erneut erzeugen. Zweiter Lauf `UNVERÄNDERT`. T023 besteht.
- [X] T038 [US3] Szenarioschlüssel `delete_fails` (Rückfrage am 16.12.2026, research.md Nachtrag R8): `true` heißt, die Löschschritte ändern die Partitionstabelle nicht (Löschfehler über Laufwerksgrenzen). Nur mit `[[step]]` und mindestens einem Löschschritt, Löschschritte nur am Ende; Endzustand = Partitionen ohne die Löschschritte, keine Reste. `scenario_values.delete_fails` nur bei gesetztem Schlüssel. Tests in tests/test_vice_testdata_units.py (gültig, ungültig je Regel, Sollwerte).
- [X] T039 [US3] Szenario tools/vice_testdata/scenarios/luns_loeschfehler.toml (Schritte des ersten Laufs von `luns_loeschen`, `delete_fails = true`) anlegen und mit VICE erzeugen, zweiter Lauf `UNVERÄNDERT`; Test in tests/test_real_images.py: Partitionsliste wie vor dem Löschen und wie `$=P`, keine Fehler, keine Reste.
- [X] T026 [US3] Beobachtungen zum Löschen über mehrere Laufwerke als Nachtrag unter R8 in specs/024-vice-mehrere-luns/research.md festhalten (was HD-Tools verschoben hat, was in den Tabellen steht).

**Checkpoint**: Löschfehler dokumentiert und an einem echten Abbild geprüft.

---

## Phase 5: User Story 4 – `drive56`-Tests ablösen (Priority: P2)

**Goal**: Nachbau von `drive56` mit gemischter Reihenfolge; keine Skips mehr wegen fehlender Testdaten.

**Independent Test**: `pytest -rs` in einem frischen Klon ohne `test_data/drive56/`.

### Tests (zuerst umstellen)

- [X] T027 [P] [US4] tests/test_dev_block.py `test_real_drive56_set_rows` auf `real_image("viele_luns")` umstellen (umbenennen in `test_real_viele_luns_set_rows`): 57 Zeilen, Zeilen 0–54 mit Status „ok“ in Tabellenreihenfolge (ID/LUN aus `c64.drives`), Endmarke mit dem Startblock aus den Größen, letzte Zeile `viele_luns.s67` hinter der Endmarke; kein Skip.
- [X] T028 [P] [US4] tests/test_disk_set.py `test_real_drive56_set_has_56_disks` auf `real_image("viele_luns")` umstellen (FR-011a): 56 Laufwerke; Anzeige heute in ID/LUN-Reihenfolge (erste drei `(0,0), (0,1), (0,2)`); jedes Laufwerk hat den Startblock aus seiner Position in `c64.drives`; nur ID 6/LUN 7 hat den Hinweis „nicht in Laufwerkstabelle“ und beginnt beim Startblock der Endmarke; keine Segmente „nicht gespeichert“. Ein Kommentar hält fest, dass die ID/LUN-Reihenfolge der Anzeige der heutige Stand ist (offener Punkt Sortierung).
- [X] T029 [P] [US4] tests/test_main_window.py `test_real_drive56_set_shows_56_rows` auf `real_image("viele_luns")` umstellen: 56 Laufwerke, `viele_luns.s67` als letztes mit „nicht in Laufwerkstabelle“, keine fehlenden Dateien, erste Partition als „Datenträger 0 Partition 1“, Öffnen in unter 2 s; kein Skip.
- [X] T030 [P] [US4] Test in tests/test_real_images.py: Unter den Szenarien gibt es eines mit 55 Laufwerken in der Tabelle, dessen Reihenfolge in `c64.drives` nicht der ID/LUN-Reihenfolge entspricht, und eine LUN-Datei außerhalb der Tabelle (FR-011, SC-003).

### Umsetzung

- [X] T031 [US4] Szenario tools/vice_testdata/scenarios/viele_luns.toml anlegen (research.md R4): DHD 4 MiB; 55 `[[drive]]` mit den Größen aus `drive56` (`.s01` 2 MiB, jede weitere Datei in ID/LUN-Reihenfolge 1 MiB größer), in der Reihenfolge aus `random.Random(56).shuffle` der 55 Einträge, einmal erzeugt und fest eingetragen (Kommentar mit Herkunft); `.s67` 56 MiB mit `in_table = false`; Partitionen `NATIVE#01` (füllt Laufwerk 0), je eine auf zwei späteren Laufwerken, eine über eine Laufwerksgrenze.
- [X] T040 [US4] Szenarioschlüssel `drives_before_steps` (Rückfrage am 16.12.2026, research.md Nachtrag R4): erste *n* Laufwerke vor den Partitionsschritten, die übrigen danach; `scenario_values.drives_before_steps` nur bei gesetztem Schlüssel. Tests in tests/test_vice_testdata_units.py (gültig, ungültig, Sollwerte, `add_drives` in zwei Teilen). In viele_luns.toml `drives_before_steps = 2`.
- [X] T032 [US4] `viele_luns` mit VICE erzeugen (Hintergrund, geschätzt 12–15 min), zweiter Lauf `UNVERÄNDERT`. Dauer, Platz im Arbeitsordner und Größe aller eingecheckten Dateien zusammen notieren (höchstens 2 MiB, SC-005). T027–T030 bestehen.
- [X] T033 [US4] Laufzeit und Platz der Testsuite messen (SC-006): `.venv/bin/python -m pytest -q -rs --durations=10` vor dem Feature (Wert aus Spec 023: 524 Tests, 12,4 s) gegen nachher, dazu `du -sh` des pytest-Basisordners nach dem Lauf; höchstens 30 s mehr und höchstens 500 MB. Ergebnis als Nachtrag unter R6 in specs/024-vice-mehrere-luns/research.md.

**Checkpoint**: Keine Skips mehr wegen fehlender Testdaten.

---

## Phase 6: Polish & Cross-Cutting Concerns

- [X] T034 Gesamtprüfung (FR-009, SC-002, SC-004): volle Testsuite `.venv/bin/python -m pytest -rs` ohne Skips; `build alle_typen` `UNVERÄNDERT`.
- [X] T035 [P] tools/vice_testdata/README.md ergänzen (FR-017): `[[drive]]`, Ablauf „add drive“ samt Steuerung der Reihenfolge über nachgelegte Dateien, die drei Szenarien, Beobachtungen zum Löschfehler, Laufzeiten.
- [X] T036 [P] Analyse-Log abschließend prüfen (CLAUDE.md, Spec 017): `git diff --stat src/` leer oder, falls ein Bugfix nötig war, `analysis_log.py`, `GLOSSARY`, `tools/vice_testdata/evaluate.py` und `analyse()` in tests/test_analysis_log.py mitgezogen.
- [X] T037 docs/OFFENE_PUNKTE.md aktualisieren (FR-017): „Weitere VICE-Szenarien“ abhaken bzw. mit Rest stehen lassen, „`drive56`-Skips ablösen“ und „Synthetische Fixtures gegenprüfen“ abhaken oder Abweichungen nennen, neuer Punkt „Laufwerk entfernen mit add drive“ (research.md R8). Bei Rückfall nach FR-002 nur den Stand aus T003 und alternative Wege eintragen.

---

## Dependencies & Execution Order

- **Phase 1 (US1)** blockiert alles; T003 entscheidet über den Umfang.
- **Phase 2** nach Phase 1; T009–T015 nach ihren Tests; T015 braucht T009–T012; T016 nach T015.
- **US2 (Phase 3)** nach Phase 2. **US3 (Phase 4)** nach US2 (gleiche Laufwerke, T021). **US4 (Phase 5)** nach Phase 2, unabhängig von US3.
- VICE-Läufe (T001, T002, T016, T022, T025, T032) nacheinander, nie parallel.
- **Phase 6** nach allen Stories.

### Parallel Opportunities

- Phase 2: T004–T008 (Tests), T010 und T011 parallel zu T009.
- US2: T017–T020.
- US4: T027–T030 (verschiedene Dateien).
- Phase 6: T035, T036.

## Parallel Example: User Story 4

```text
T027 tests/test_dev_block.py
T028 tests/test_disk_set.py
T029 tests/test_main_window.py
T030 tests/test_real_images.py
```

## Implementation Strategy

1. **MVP**: Phase 1 (Vorversuch). Danach steht fest, ob und in welchem Umfang das Feature umsetzbar ist.
2. **Inkrement 2**: Phase 2 und US2 (`luns_grenze`).
3. **Inkrement 3**: US4 (`viele_luns`, `drive56`-Skips weg).
4. **Inkrement 4**: US3 (`luns_loeschen`).
5. **Abschluss**: Phase 6.
