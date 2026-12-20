---

description: "Task list for Große Funktionen aufteilen"
---

# Tasks: Große Funktionen aufteilen

**Input**: Design documents from `/specs/031-grosse-funktionen-aufteilen/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/analysis-log-package.md, quickstart.md

**Tests**: verlangt. Die Spec fordert Absicherung vor jedem Umbau (FR-003, FR-005, FR-006) und einen Test für die neue ruff-Regel (US4).

**Organization**: Je User Story gilt **erst absichern, dann umbauen**. Die Absicherungstests einer Story werden fertiggestellt und grün, bevor ihr Umbau beginnt. Danach werden sie nicht mehr geändert, außer an Importen (FR-006, SC-007). Reihenfolge nach plan.md: US1 → US3 → US2 → US4. US3 (Analyse-Log) kommt vor US2 (Generator), weil der Generator das Analyse-Log über `tools/vice_testdata/evaluate.py` nutzt. So läuft der Lauf mit echtem VICE (T033) gegen die fertige Aufteilung des Logs.

**Analyse-Log**: Der Inhalt ist nicht betroffen, die Vergleichsdateien aus T009–T012 halten ihn fest. Betroffen ist nur der Aufbau des Codes (US3) und der Verweis in CLAUDE.md (T021). Zeigt sich beim Umbau ein echter Fehler, wird er nicht im Refactoring behoben: Er kommt als eigener Bugfix mit Analyse-Log nach CLAUDE.md oder als offener Punkt in docs/OFFENE_PUNKTE.md (FR-001).

**Befehle**: Python ist `.venv/bin/python`. Alle Prüfungen: `.venv/bin/python -m tools.check`. Komplexität anzeigen: `ruff check --select C901 --config 'lint.mccabe.max-complexity=15' --output-format concise src tools tests`.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: parallel ausführbar (andere Datei, keine offene Abhängigkeit)
- **[Story]**: zugehörige User Story (US1–US4)

---

## Phase 1: Setup

- [X] T001 Ausgangslage festhalten: `time .venv/bin/python -m tools.check` (Zahl der Tests, Laufzeit von pytest) und die Komplexitätsliste mit Grenze 10 für `src tools tests` als Abschnitt „Ausgangslage Testsuite“ in specs/031-grosse-funktionen-aufteilen/research.md notieren. Das ist der Vergleichswert für SC-006

---

## Phase 2: Foundational

Keine gemeinsamen Vorarbeiten. Jede Story bringt ihre eigene Absicherung mit.

---

## Phase 3: User Story 1 – Laufwerksanordnung in verständlichen Schritten (Priority: P1) 🎯 MVP

**Goal**: `build_disk_layouts` besteht aus benannten Teilschritten. Jede Funktion in `disk_set.py` hat höchstens Komplexität 15. Der Mutationslauf meldet 0 Überlebende und 0 „ohne Test“.

**Independent Test**: quickstart.md Schritt 1 und 4.

### Absicherung

- [X] T002 [US1] Ausgangslauf: `rm -rf mutants`, dann `.venv/bin/python -m tools.mutation "cmd_partitionscout.disk_set*"`. Erwartet: `disk_set` mit 0 überlebt, 0 ohne Test, Rückgabewert 0. Zahlen und Dauer als „Nachtrag R1: Ausgangslauf“ in specs/031-grosse-funktionen-aufteilen/research.md. Weicht das Ergebnis ab, wird vor dem Umbau geklärt, warum

### Umbau

- [X] T003 [US1] In src/cmd_partitionscout/disk_set.py die Funktion `build_disk_layouts` nach research.md R2 aufteilen. Neu sind die nicht öffentliche, unveränderliche Datenklasse `_DiskPlace` mit den Feldern aus data-model.md (`_DiskPlace.key`, `_DiskPlace.item`, `_DiskPlace.name`, `_DiskPlace.start`, `_DiskPlace.blocks`, `_DiskPlace.end`, `_DiskPlace.display`) sowie die Funktionen `_place_disks`, `_owned_ends`, `_display_extent` und `_disk_notes(place, table, in_map, further_signatures)`. Kommentare der bisherigen Absätze wandern als englische Docstrings in die Teilfunktionen. Reihenfolge der Hinweise und alle Texte bleiben unverändert. `DiskLayout` und die Signatur von `build_disk_layouts` bleiben gleich. Danach `.venv/bin/python -m tools.check` grün, ohne Änderung an Tests
- [X] T004 [US1] R1 bestätigen: `.venv/bin/python -m tools.mutation "cmd_partitionscout.disk_set*"` **ohne** `mutants/` zu löschen. Erwartet: Mutanten der neuen Teilfunktionen als „ohne Test“ wie im Vorversuch. Dann `rm -rf mutants` und denselben Lauf wiederholen. Erwartet: 0 überlebt, 0 ohne Test. Beide Ergebnisse als „Nachtrag R1: Bestätigung“ in specs/031-grosse-funktionen-aufteilen/research.md. Überlebt ein Mutant: Test ergänzen in tests/test_disk_set.py oder begründete Ausnahme wie in Spec 030
- [X] T005 [P] [US1] Test zuerst in tests/test_mutation_tool.py: Bleiben Mutanten in der Spalte „ohne Test“, gibt die Zusammenfassung von tools/mutation.py den Hinweis aus research.md R1 aus. Ohne solche Mutanten fehlt er. Dann den Hinweis in tools/mutation.py umsetzen (Text deutsch, Kommentar englisch)
- [X] T006 [P] [US1] In docs/MUTATIONSTESTS.md einen Abschnitt „Mutanten ohne Test nach einem Refactoring“ ergänzen: Ursache nach research.md R1 (Testzuordnung wird nur für geänderte Tests neu gesammelt), Abhilfe `mutants/` löschen, Verweis auf den Hinweis aus T005
- [X] T007 [US1] Kontrolle: Die Komplexitätsliste zeigt keine Funktion aus src/cmd_partitionscout/disk_set.py über 15. `.venv/bin/python -m tools.check` ist grün

**Checkpoint**: US1 fertig und für sich prüfbar.

---

## Phase 4: User Story 3 – Analyse-Log in Schritt-Bausteinen (Priority: P2)

**Goal**: Aus `analysis_log.py` wird das Paket `analysis_log/` nach contracts/analysis-log-package.md. Das Log bleibt Zeichen für Zeichen gleich. Keine Funktion liegt über 15, kein Modul über 400 Zeilen. Dazu kommt die Testhilfe `assert_view_hints_in_log` unter die Grenze (FR-013).

**Independent Test**: quickstart.md Schritt 2.

### Absicherung (vor dem Umbau fertig und eingecheckt)

- [X] T008 [US3] Neue Datei tests/test_analysis_log_snapshots.py: parametrisiert über alle Szenarien aus `real_images.scenario_names()` mit der gemeinsamen Fixture `real_image` aus tests/conftest.py. Die Auswertung läuft wie `analyse()` in tests/test_analysis_log.py mit festem `OPENED_AT`, der Vergleich über `assert_matches_snapshot` aus tests/snapshots.py. Inhalt nach data-model.md „Vergleichsdateien“ → `analysis_log-<fall>.json` (Schlüssel `log`, `text`, `markdown`), Name `analysis_log-<szenario>`
- [X] T009 [US3] In tests/test_analysis_log_snapshots.py die abgebrochenen Öffnungen ergänzen (`build_failed_open_log`): gesperrt, nicht gefunden, kein Zugriff, LUN-Datei gesperrt, jeweils mit und ohne weiterhin geöffnete Datei. Aufbau wie die bestehenden Fälle in tests/test_analysis_log.py, Namen `analysis_log-abgebrochen-<grund>`
- [X] T010 [US3] In tests/test_analysis_log_snapshots.py synthetische Fälle mit tests/lun_fixtures.py für die heute ungetesteten Wege aus research.md „Ausgangslage“ ergänzen: Konfigurationsblock nicht lesbar (analysis_log.py 893–895), Partitionstabelle nicht gelesen (900), Lage der Tabelle hinter dem Dateiende ohne Feld `$5E6` (657→659). Namen `analysis_log-synthetisch-<grund>`. Lässt sich ein Weg über die öffentliche Auswertung nicht erreichen, wird `build_open_log` direkt mit passenden Ergebnisobjekten aufgerufen und das im Test begründet
- [X] T011 [US3] Vollständigkeit prüfen: `.venv/bin/python -m pytest tests/test_analysis_log_snapshots.py -q --cov=cmd_partitionscout.analysis_log --cov-branch --cov-report=term-missing`. Ziel: 100 % Zeilen und Zweige. Für jede Lücke einen Fall ergänzen (T008–T010). Danach die Vergleichsdateien mit `CMD_PS_UPDATE_SNAPSHOTS=1` schreiben, ihren Inhalt stichprobenartig gegen den Reiter „Analyse“ prüfen und alles in tests/snapshots/ ablegen
- [X] T012 [US3] Teilprüfungen der Abdeckungsregel absichern (research.md R10): In tests/test_analysis_log.py je Regel von `assert_view_hints_in_log` einen Test anlegen. Er verfälscht das Log eines passenden echten Szenarios gezielt (Hinweis entfernt oder Stufe geändert) und erwartet einen `AssertionError` mit der bisherigen Meldung. Regeln: Hinweise der Datenträger, nicht gespeicherte Bereiche, Zeilen der Laufwerkstabelle, Partitionen ohne passende Daten, Überschneidungen, gelöschte Partitionen
- [X] T013 [US3] Zwischenstand: `.venv/bin/python -m tools.check` grün. Die Absicherung von T008–T012 ist damit vollständig. Ab hier werden diese Tests und die Dateien `tests/snapshots/analysis_log-*.json` nicht mehr geändert

### Umbau

- [X] T014 [US3] Paket anlegen: `git mv src/cmd_partitionscout/analysis_log.py src/cmd_partitionscout/analysis_log/model.py`. Dann aufteilen in die Module aus contracts/analysis-log-package.md. Zuerst `model.py` (Stufen, Sprungziele, Datenklassen), `glossary.py` (`GLOSSARY`, Suchmuster, `explain`) und `drafts.py` (Formatierhilfen, `_Entry`, `_Step`, `finish`, `skipped`, `_STEP_TITLES`, `_LOCK_REASONS`). Abhängigkeiten nur in die Richtung des Vertrags. Englischer Modul-Docstring je Modul, Verweis auf Spec 017
- [X] T015 [US3] Schritt-Module anlegen in src/cmd_partitionscout/analysis_log/: `steps_open.py` (Schritte 1–4: `_step_check`, `_step_search`, `_step_lock`, `_step_signature`), `steps_config.py` (Schritte 5–6), `steps_partitions.py` (Schritt 7) und `steps_layout.py` (Schritte 8–10). Die Funktionen werden unverändert verschoben
- [X] T016 [US3] Aufbau und Ausgabe in src/cmd_partitionscout/analysis_log/ anlegen: `build.py` (`build_open_log`, `build_failed_open_log`), `export.py` (`log_to_text`, `log_to_markdown`, `TIME_FORMAT`, `SEVERITY_MARKS`) und `__init__.py` mit allen öffentlichen Namen aus contracts/analysis-log-package.md in `__all__`. `model.py` enthält danach nur noch das Modell. `.venv/bin/python -m tools.check` ist grün, insbesondere tests/test_analysis_log_snapshots.py, ohne Änderung an Tests oder Vergleichsdateien
- [X] T017 [US3] Test zum Vertrag in tests/test_analysis_log.py: Jeder Name aus der Tabelle „Öffentliche Namen“ in contracts/analysis-log-package.md ist über `cmd_partitionscout.analysis_log` importierbar und steht in `__all__`. Kein Modul des Pakets importiert PySide6. Vorher geprüft (17.12.2026): Kein Test und kein Werkzeug importiert Unterstrich-Namen aus `analysis_log`
- [X] T018 [US3] In src/cmd_partitionscout/analysis_log/steps_partitions.py die Funktion `_step_partition_table` nach research.md R3 aufteilen: Kopf mit Lage der Tabelle, `_entry_line` für einen Eintrag (leer, gelöscht, verworfen, übernommen mit oder ohne Hinweis), Abschluss mit Abbruch bzw. Überschneidungen und Ergebnissatz. Vergleichsdateien bleiben unverändert grün
- [X] T019 [US3] Kontrolle des Pakets: Keine Funktion in src/cmd_partitionscout/analysis_log/ liegt über Komplexität 15, auch `_step_signature` nicht, und kein Modul hat mehr als 400 Zeilen (`wc -l`) (SC-002). Bei Überschreitung im passenden Modul weiter aufteilen
- [X] T020 [US3] In tests/log_coverage.py die Funktion `assert_view_hints_in_log` nach research.md R10 in Teilprüfungen aufteilen (`_assert_disk_notes`, `_assert_unstored`, `_assert_drive_rows`, `_assert_partition_hints` …). Reihenfolge und Meldungen bleiben, Komplexität jeder Funktion höchstens 15. Die Tests aus T012 und die Abdeckungstests in tests/test_analysis_log.py und tests/test_mutations.py bleiben unverändert grün
- [X] T021 [P] [US3] CLAUDE.md, Abschnitt „Analyse-Log (Spec 017)“: Der Verweis „Das Log wird in `src/cmd_partitionscout/analysis_log.py` … aufgebaut“ nennt jetzt das Paket `src/cmd_partitionscout/analysis_log/`. Dazu ein Satz zur Zuordnung Auswertungsdatei → Schritt-Modul (Tabelle „Untermodule“ in contracts/analysis-log-package.md). Den Rest des Abschnitts unverändert lassen (research.md R9)

**Checkpoint**: US3 fertig. `git diff <Stand nach T013> -- tests/snapshots/analysis_log-*.json` ist leer.

---

## Phase 5: User Story 2 – Testdaten-Generator in Bausteinen (Priority: P2)

**Goal**: `build_scenario`, `scenario_from_dict` und `_installs` liegen unter Komplexität 15. Meldungen, Ablauf und erzeugte Abbilder bleiben gleich. Der Lauf mit echtem VICE meldet für jedes Szenario `UNVERÄNDERT`.

**Independent Test**: quickstart.md Schritt 3 und 5.

### Absicherung (vor dem Umbau fertig und eingecheckt)

- [X] T022 [US2] `Pipeline` in tests/test_vice_testdata_build.py um eine Aufzeichnung nach data-model.md „Vergleichsdateien“ → `build-<szenario>.json` erweitern. `FakeSession` merkt sich je Instanz Abbild (Dateiname), `system_disk` und `quit_called`. Ausgabezeilen werden mit einer Funktion normiert, die Dauern (`12.8 s`, `11 min 40 s`, `(3.2 s; …)`) zu `<t>` macht. Dazu eine Methode `record()`, die `calls`, `drive_calls`, `sessions`, `lines` und `result` (ohne `diag`) als JSON-taugliche Daten liefert. Bestehende Tests bleiben unverändert grün
- [X] T023 [US2] Neue Datei tests/test_vice_testdata_build_snapshots.py: parametrisiert über alle Szenarien aus tools/vice_testdata/scenarios/ mit Vergleichsdatei aus `Pipeline.record()`, Name `build-<szenario>`. Szenarien, die die Attrappe heute nicht durchläuft, werden im Test mit Grund ausgelassen und in research.md R5 als Nachtrag notiert
- [X] T024 [US2] Tests für die ungetesteten Zweige von `build_scenario` in tests/test_vice_testdata_build.py (Liste in research.md „Ausgangslage“ und R5): alter LUN-Ordner vorhanden, Klick auf die Laufwerksanzeige wiederholt, Neustarts bei Installationsschritten und bei den Partitionsschritten, abweichende VICE-Version (Warnung), Hänger in „add drive“ und beim Entfernen mit Diagnoseordner `haenger-<art>-<n>`, falsche Reihenfolge der Laufwerke, falsche LUN-Dateien, Abweichungen aus `build_expected` als Warnung, `expect_beyond_end` erfüllt und verletzt. Jeder Test prüft Meldung bzw. Warnung im Wortlaut und, bei Fehlern, dass VICE beendet wurde
- [X] T025 [P] [US2] Tests in tests/test_vice_testdata_units.py für jede noch ungeprüfte Fehlermeldung von `scenario_from_dict`, `_installs` und `_partitions_and_steps` (tools/vice_testdata/scenario.py, Zeilen laut research.md „Ausgangslage“: 381, 388, 394, 456, 464, 499, 520, 546, 574), jeweils mit Feld und exaktem Text über die bestehende Parametrisierung
- [X] T026 [P] [US2] Test in tests/test_vice_testdata_units.py: `jsonable(load_all())` entspricht der Vergleichsdatei `scenarios.json` (data-model.md „Vergleichsdateien“)
- [X] T027 [US2] Vollständigkeit prüfen: `.venv/bin/python -m pytest tests/test_vice_testdata_build.py tests/test_vice_testdata_build_snapshots.py tests/test_vice_testdata_units.py -q --cov=tools.vice_testdata.build --cov=tools.vice_testdata.scenario --cov-branch --cov-report=term-missing`. Ziel: alle Zeilen und Zweige von `build_scenario`, `scenario_from_dict` und `_installs` abgedeckt, Lücken mit T024/T025 schließen. Zwischenmessung der Laufzeit von `.venv/bin/python -m tools.check` gegen T001 (SC-006: höchstens 35 s mehr). Vergleichsdateien mit `CMD_PS_UPDATE_SNAPSHOTS=1` schreiben und stichprobenartig prüfen. `.venv/bin/python -m tools.check` grün. Ab hier werden die Tests aus T022–T026 und die Dateien `tests/snapshots/build-*.json` und `scenarios.json` nicht mehr geändert

### Umbau

- [X] T028 [US2] In tools/vice_testdata/scenario.py aus `_installs` die Prüfung einer Installation als `_install(raw, index, first, mode, disk_blocks, disk_field, source)` herauslösen, dazu `_install_options` für `clear_below` und `expect_error` (research.md R6). Reihenfolge der Prüfungen unverändert
- [X] T029 [US2] In tools/vice_testdata/scenario.py `scenario_from_dict` in Teilprüfungen in heutiger Reihenfolge aufteilen (research.md R6): `_check_name_and_keys`, `_image_sizes`, `_hints_and_beyond`, `_top_level_steps`, `_drives_before`, `_visible_after_installs`. Die doppelte Prüfung der Partitionsliste wird nur dann mit `_partitions_and_steps` zusammengelegt, wenn Feldnamen und Reihenfolge der Meldungen gleich bleiben
- [X] T030 [US2] In tools/vice_testdata/build.py die Klasse `_ScenarioBuild` nach data-model.md anlegen (Felder `_ScenarioBuild.settings` … `_ScenarioBuild.total`). Je Abschnitt eine Methode nach research.md R6: `prepare_files`, `vice`, `install_all` mit `install`/`compose`, `add_drives_part`, `run_partition_steps`, `remove_and_check_drives`, `read_drive`, `check_partitions`, `scrub_and_store`. `build_scenario` behält Signatur, Rückgabe und den `try/except`-Rahmen mit `_save_diagnosis` und `session.quit()`. `_ScenarioBuild.session` folgt der Regel aus data-model.md: Sie zeigt auf die zuletzt gestartete Sitzung, ist nach dem Lesen des Laufwerksstatus `None`, und im Fehlerfall wird genau diese Sitzung beendet. `_ScenarioBuild.drive_table` bleibt ohne Laufwerke `None` (data-model.md)
- [X] T031 [US2] Kontrolle: Keine Funktion in tools/vice_testdata/ liegt über Komplexität 15. `.venv/bin/python -m tools.check` ist grün. `git diff <Stand nach T027> -- tests/` zeigt höchstens geänderte Importe (SC-007)
- [X] T032 [US2] Generator-Aufruf über die Kommandozeile ohne VICE prüfen: `.venv/bin/python -m tools.vice_testdata build --help` und `scrub --help` laufen wie vorher, ebenso `build` mit einem unbekannten Szenario (gleiche Fehlermeldung). tests/test_vice_testdata_cli.py ist grün
- [X] T033 [US2] Lauf mit echtem VICE (research.md R7, quickstart.md Schritt 5): `.venv/bin/python -m tools.vice_testdata build --all`, danach `git status test_data`. Erwartet: alle Szenarien `UNVERÄNDERT`, keine Änderung unter test_data/. Ergebnis, Laufzeit und gegebenenfalls Abweichungen mit Ursache als „Nachtrag R7“ in specs/031-grosse-funktionen-aufteilen/research.md. Bei einer Abweichung: `git restore test_data/real` und untersuchen, bevor es weitergeht

**Checkpoint**: US2 fertig.

---

## Phase 6: User Story 4 – Obergrenze für Komplexität (Priority: P3)

**Goal**: ruff meldet jede Funktion über 15, nur der Petspeed-Decompiler ist ausgenommen.

**Independent Test**: quickstart.md Schritt 1.

- [X] T034 [US4] Test zuerst in tests/test_check.py (research.md R8): ruff mit der Projektkonfiguration (`--config pyproject.toml` bzw. Lauf im Projektordner) auf zwei erzeugte Dateien im Temp-Ordner anwenden. Eine Funktion mit Komplexität 16 wird mit C901 gemeldet, eine mit 15 nicht. Ein weiterer Test prüft, dass eine Funktion mit Komplexität 16 unter `tools/petspeed_decompiler/` nicht gemeldet wird. Der Test schlägt vor T035 fehl
- [X] T035 [US4] In pyproject.toml unter `[tool.ruff.lint]` `select` um `"C90"` ergänzen, `[tool.ruff.lint.mccabe] max-complexity = 15` anlegen und in `per-file-ignores` für `"tools/petspeed_decompiler/*"` `"C901"` ergänzen. Englische Kommentare: Grund der Grenze mit Verweis auf Spec 031, Grund der Ausnahme (wird beim eigenen Repo aufgeteilt, docs/OFFENE_PUNKTE.md)
- [X] T036 [US4] `.venv/bin/python -m tools.check` grün. Meldet ruff noch eine Funktion über 15, wird sie aufgeteilt oder als Befund notiert und mit dem Anwender geklärt, nicht ausgenommen

**Checkpoint**: US4 fertig, alle Stories erledigt.

---

## Phase 7: Polish & Cross-Cutting Concerns

- [X] T037 [P] docs/OFFENE_PUNKTE.md: Punkt „Große Funktionen aufteilen“ abhaken mit Datum und Ergebnis (FR-010): Komplexität vorher/nachher je Funktion, Zahl neuer Tests, Ergebnis des Mutationslaufs (T004) und des Laufs mit echtem VICE (T033), Verweis auf specs/031-grosse-funktionen-aufteilen/. Den geplanten Punkt „Petspeed-Decompiler … veröffentlichen“ um „`render` (74) und `decode` (28) unter die Grenze 15 aufteilen, dann Ausnahme in pyproject.toml entfernen“ ergänzen
- [X] T038 [P] docs/SPEC_ABDECKUNG.md: Zeile „Stand“ um „nach dem Aufteilen großer Funktionen (Spec 031), <n> Tests“ ergänzen
- [X] T039 Analyse-Log-Prüfung nach CLAUDE.md: Bestätigen, dass `GLOSSARY` und alle Vergleichsdateien `tests/snapshots/analysis_log-*.json` seit T013 unverändert sind und der Abdeckungstest grün ist. Ergebnis als Satz unter „Nachträge“ in specs/031-grosse-funktionen-aufteilen/research.md
- [X] T040 quickstart.md vollständig durchgehen (Schritte 1–6). Laufzeit von pytest mit T001 vergleichen (SC-006: höchstens 35 s mehr). `Status` in specs/031-grosse-funktionen-aufteilen/spec.md auf `Implemented` setzen

---

## Dependencies & Execution Order

- **Phase 1** → **Phase 3 (US1)** → **Phase 4 (US3)** → **Phase 5 (US2)** → **Phase 6 (US4)** → **Phase 7**.
- Innerhalb jeder Story: alle Absicherungsaufgaben vor der ersten Umbauaufgabe (T002 vor T003, T013 vor T014, T027 vor T028).
- US1, US2 und US3 hängen fachlich nicht voneinander ab und könnten in anderer Reihenfolge laufen. Die gewählte Reihenfolge folgt plan.md: der fachliche Kern zuerst, das Log vor dem Generator wegen `evaluate.py`.
- US4 setzt US1–US3 voraus, weil die Regel sonst `tools.check` rot macht.
- T033 (echter VICE-Lauf, ca. 25 min) nach T028–T032.

## Parallel Opportunities

- US1: T005 und T006 parallel nach T004 (andere Dateien).
- US3: T021 parallel zu T018–T020.
- US2: T025 und T026 parallel zu T022–T024 (andere Datei). T028 und T029 vor T030 (andere Datei, aber derselbe Prüflauf).
- Phase 7: T037 und T038 parallel.

## Implementation Strategy

- **MVP**: Phase 1 und Phase 3 (US1). Der fachliche Kern ist aufgeteilt und durch Mutationstests bestätigt; die Ursache für „ohne Test“ ist geklärt und dokumentiert. Danach kann jederzeit pausiert werden.
- **Inkrementell**: Jede weitere Story endet mit grünem `tools.check` und kann für sich abgeschlossen werden. Commits nur auf ausdrücklichen Wunsch (CLAUDE.md). Sinnvoll wäre je ein Commit nach der Absicherung und nach dem Umbau einer Story, damit FR-006 im Verlauf sichtbar bleibt.
