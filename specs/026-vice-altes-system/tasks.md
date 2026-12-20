---

description: "Task list for feature 026"
---

# Tasks: Altes System unter neuem System im Testdaten-Generator

**Input**: Design documents from `/specs/026-vice-altes-system/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/files.md, contracts/app.md, quickstart.md

**Tests**: Ja. FR-010 bis FR-012 verlangen automatische Tests.

- Alles, was ohne VICE läuft, bekommt pytest-Tests: Signatursuche, `DiskNote`, Analyse-Log, Schema `[[install]]`, `install_dos` mit Ersatz-Session, Zusammensetzen, Scrubben, Sollwerte.
- Die Läufe mit VICE werden manuell nach quickstart.md geprüft, wie in Spec 021–024.

**Organization**:

- US1 (Vorversuch) ist erledigt.
- US3 (Anwendung) kommt vor US2 (Werkzeug), weil das Scrubben im Werkzeug die neue Auswertung (`further_x_blocks`) für den Vergleich vor und nach dem Scrubben braucht.
- US4 (`start_max`) hängt nur von Phase 2 ab und kann jederzeit danach laufen.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: kann parallel laufen (andere Datei, keine offene Abhängigkeit)
- **[Story]**: zugehörige User Story (US1–US4)

---

## Phase 1: User Story 1 – Klären, welches System HD-DOS benutzt (Priority: P1)

**Goal**: belegt, wie ein zweites `create sys` abläuft und welches System HD-DOS bootet.

**Independent Test**: research.md R1–R5.

- [X] T001 [US1] Vorversuch zweites `create sys` (Installationsmodus, `Y` und `N`) und zusammengesetztes Abbild, festgehalten in specs/026-vice-altes-system/research.md R1–R5
- [X] T002 [US1] Klärung nach dem Vorversuch (Szenarien und Hinweis) in specs/026-vice-altes-system/spec.md, Abschnitt Clarifications

---

## Phase 2: Grundlagen (blockiert US2, US3, US4)

- [X] T003 D7 klären: mit dem Abbild `zwei_n_fehler.dhd` aus dem Vorversuch (Scratchpad `spike/`, sonst mit dem Wegwerfskript neu erzeugen) einzeln `hdtools.drive_status` und `hdtools.read_partition_dir` aufrufen und festhalten, was sie liefern oder wie sie scheitern (Bildschirmtext). Ergebnis als Nachtrag zu D7 in specs/026-vice-altes-system/research.md. Danach festlegen, wie `build.py` bei `expect_error` die Sollwerte abholt (T025).
- [X] T004 Ausgangslage sichern: `.venv/bin/python -m pytest -q` laufen lassen und Laufzeit und Zahl der Tests notieren (Vergleich für SC-005). Zusätzlich die Dauer von `find_cmd_hd_signature` für das entpackte `gross.dhd` messen. Ergebnis: 708 Tests in 21,4 s; Suche in `gross` 0,2–0,3 ms.

---

## Phase 3: User Story 3 – Anwendung findet das richtige System und nennt weitere Signaturen (Priority: P1)

**Goal**: Die Suche läuft bis zum Dateiende, gewählt wird die erste Signatur. Weitere Signaturen erscheinen als Hinweis am Datenträger 0 und im Analyse-Log (contracts/app.md).

**Independent Test**: quickstart.md A mit einem synthetischen Abbild mit Signaturen bei 384 und 4096.

### Tests für User Story 3

- [X] T005 [P] [US3] Tests in tests/test_dhd_analysis.py anpassen und ergänzen:
  - `signature_candidates(size)` ohne zweiten Parameter liefert alle Stellen; die bestehenden Asserts mit `found_x` umschreiben.
  - Datei mit Signaturen bei 384 und 4096 ergibt `x_blocks == 384` und `further_x_blocks == (4096,)` (data-model.md `CmdHdSearchResult.further_x_blocks`).
  - Datei mit einer Signatur ergibt `further_x_blocks == ()`.
  - Bei fehlender Signatur oder Lesefehler ist ebenfalls `further_x_blocks == ()`.
- [X] T006 [P] [US3] Tests in tests/test_disk_set.py: `build_disk_layouts(..., further_signatures=(4096,))` hängt genau einen `DiskNote` mit den Feldern aus data-model.md („DiskNote further_signature“: `kind`, `short`, `detail` mit Dateiversatz `$2005F0`, `warning`) an den Datenträger ID 0/LUN 0, hinter die bisherigen Notizen. Andere Datenträger und der Aufruf ohne Parameter bleiben unverändert.
- [X] T007 [P] [US3] Tests in tests/test_analysis_log.py:
  - Im Schritt „CMD-HD-Signatur suchen“ stehen die Einträge in der Reihenfolge aus data-model.md: Hinweis je weiterer Signatur, danach die Info-Zusammenfassung hinter dem Treffer, und das Ergebnis mit dem Zusatz zu weiteren Signaturen.
  - Die Stufe des Schritts ist Hinweis.
  - Bei einer Signatur gibt es nur die Zusammenfassung „keine weitere Signatur“, die Einzahlform gilt bei genau einer Stelle dahinter.
  - Das `GLOSSARY` enthält „weitere Signatur“.
  - Der Abdeckungstest (`assert_view_hints_in_log`) besteht für ein synthetisches Abbild mit zwei Signaturen.
  - Bestehende Erwartungen an den Signaturschritt werden an die neue Zusammenfassung angepasst.

### Implementierung für User Story 3

- [X] T008 [US3] src/cmd_partitionscout/dhd_analysis.py:
  - `signature_candidates(file_size)` ohne `found_x`.
  - `find_cmd_hd_signature` sucht bis zum Dateiende und füllt `CmdHdSearchResult.further_x_blocks` (data-model.md `CmdHdSearchResult.further_x_blocks`, contracts/app.md).
  - Docstrings an D4 (research.md) anpassen.
- [X] T009 [US3] src/cmd_partitionscout/disk_set.py: `build_disk_layouts` bekommt den Parameter `further_signatures=()` und hängt je Stelle einen `DiskNote` „further_signature“ an ID 0/LUN 0 (data-model.md „DiskNote further_signature“). Den Text als Funktion oder Konstante ablegen, damit Log und Tests ihn teilen.
- [X] T010 [US3] src/cmd_partitionscout/analysis_log.py:
  - `_step_signature` nach data-model.md „Analyse-Log, Schritt 4“: Hinweis je weiterer Signatur mit Werten `Datei $…`, Zusammenfassung hinter dem Treffer, Zusatz im Ergebnis, Stufe Hinweis bei weiteren Signaturen.
  - Aufruf von `signature_candidates` anpassen.
  - `GLOSSARY` und `_GLOSSARY_PATTERNS` um „weitere Signatur“ ergänzen.
- [X] T011 [US3] src/cmd_partitionscout/main_window.py `_show_disk_set`: `further_signatures=cmd_hd_result.further_x_blocks` beim zweiten Aufruf von `build_disk_layouts` übergeben (contracts/app.md).
- [X] T012 [US3] Nachbildungen mitziehen (CLAUDE.md):
  - tools/vice_testdata/evaluate.py: Parameter an `build_disk_layouts`, Feld `Evaluation.further_x_blocks` (data-model.md `Evaluation.further_x_blocks`).
  - `analyse()` in tests/test_analysis_log.py: gleicher Parameter an `build_disk_layouts`.
- [X] T013 [US3] Alle Abbilder mit einer Signatur unverändert: Test in tests/test_real_images.py, der jedes eingecheckte Szenario aus `manifest.json` auswertet und `further_x_blocks == ()` sowie keinen `DiskNote` „further_signature“ erwartet. Danach die ganze Testsuite einschließlich tests/test_mutations.py laufen lassen. Geänderte Befunde der Mutationstests erklären und anpassen, vor allem Mutationen, die eine Signatur kopieren oder verschieben.

**Checkpoint**: Die Anwendung erfüllt FR-009 bis FR-011 mit synthetischen Daten, die Testsuite ist grün.

---

## Phase 4: User Story 2 – Szenario mit mehreren Installationen (Priority: P1)

**Goal**: `[[install]]` mit `compose` und `reinstall`, Installationsmodus, Scrubben mehrerer Systeme. Die Szenarien `altes_system` und `neuinstallation_abgebrochen` sind eingecheckt.

**Independent Test**: quickstart.md B (die zwei Szenarien) und C.

### Tests für User Story 2

- [X] T014 [P] [US2] Tests für das Schema in tests/test_vice_testdata_units.py: alle Prüfregeln aus data-model.md „Prüfung beim Laden“ mit je einem Fehlerfall (Datei, Feld, Grund) und gültige Beispiele aus contracts/files.md. Abgeleitet: `Scenario.partitions` (untere Installation bei `compose`, leer bei `expect_error`) und `install_start_block` (data-model.md `Scenario.install_mode`, `Scenario.installs`, `ScenarioInstall.start_block`, `ScenarioInstall.clear_below`, `ScenarioInstall.expect_error`). Bestehende Szenarien laden unverändert, mit `installs == ()`.
- [X] T015 [P] [US2] Tests für `install_dos` mit Ersatz-Session in tests/test_vice_testdata_units.py:
  - `clear_below=False` tippt `N`.
  - `expect_error="WRITE ERROR 4"` gibt bei passendem Bildschirm zurück.
  - Bei Erfolg statt Fehler und bei einem anderen Fehler gibt es `HdToolsError`.
  - Das bisherige Verhalten ohne neue Parameter bleibt.
  - Test für `click_install_mode` mit Ersatz-`XServer`: Klickpunkt aus den Einstellungen, Wiederholung bei geschlossenem Menü.
- [X] T016 [P] [US2] Tests für das Zusammensetzen in tests/test_vice_testdata_units.py mit synthetischen Dateien: Die Bytes unter `X_oben·512` kommen aus der unteren Datei, der Rest aus der oberen. Endet eine untere Partition nicht unterhalb des oberen Startblocks, kommt ein Fehler, der Partition, Ende und Startblock nennt.
- [X] T017 [P] [US2] Tests für das Scrubben in tests/test_vice_testdata_units.py (data-model.md „Scrub-Bereiche“):
  - Zwei Systeme: Konfigurationsblock und Tabellensektoren beider bleiben, genullt wird bis zum Ende des oberen Systems.
  - Ohne gültige Systempartition gilt als Ende `(X + 144)·512`, ohne `ScrubError`.
  - Eine Signatur mit gültiger Systempartition liefert dieselben Bereiche wie bisher.
  - Ist die Partitionstabelle eines weiteren Systems nicht lesbar, bleibt nur dessen Konfigurationsblock erhalten, ohne Fehler.
- [X] T018 [P] [US2] Tests für die Sollwerte in tests/test_vice_testdata_units.py: `build_expected` schreibt `install_mode` und `installs` nach data-model.md „Sollwerte“. Ohne Installationen ist die Ausgabe byte-gleich wie bisher.

### Implementierung für User Story 2

- [X] T019 [US2] tools/vice_testdata/scenario.py: `ScenarioInstall` und `Scenario.install_mode`/`Scenario.installs` mit allen Prüfregeln (data-model.md `ScenarioInstall.*`, `Scenario.install_mode`, `Scenario.installs`). Partitionen und Schritte je Installation über die vorhandenen Helfer (`_partition`, Schritte abspielen). Modul-Docstring ergänzen.
- [X] T020 [P] [US2] tools/vice_testdata/config.py: `Settings.click_install_item` mit Schlüssel `[click] install_item`, Vorgabe (185, 562) (data-model.md `Settings.click_install_item`).
- [X] T021 [US2] tools/vice_testdata/hdtools.py:
  - `click_install_mode` nach dem Muster von `click_config_mode`, mit `_wait_menu_open` und Bildschirmfotos `install-*.png`.
  - `install_dos(session, start_block, clear_below=True, expect_error=None)` nach research.md D3. Auf „PRESS RESET ON HD“ oder „WRITE ERROR“ warten und das Ende prüfen.
- [X] T022 [US2] tools/vice_testdata/scrub.py: `keep_list` und `scrub_generated` nach data-model.md „Scrub-Bereiche“ und research.md D6. Die Tabelle weiterer Systeme mit `read_partition_table` ab deren X lesen. Konstante für 144 Blöcke mit Verweis auf `create sys` Zeile 1660.
- [X] T023 [US2] tools/vice_testdata/build.py, Zweig `compose` (research.md D2):
  - Jede Installation auf eigener Rohdatei bauen (Installation plus Schritte über die vorhandenen Abläufe).
  - Lage mit `evaluate` prüfen und zusammensetzen.
  - Sollwerte mit frischem VICE vom zusammengesetzten Abbild holen.
  - Ausgabezeilen nach contracts/files.md „Ablauf build“.
- [X] T024 [US2] tools/vice_testdata/build.py, Zweig `reinstall` (research.md D3):
  - Installation 1 samt Schritten bauen.
  - Danach frisches VICE mit `click_install_mode` und `install_dos` mit `clear_below`/`expect_error` der zweiten Installation.
  - Ausgabezeilen nach contracts/files.md.
- [X] T025 [US2] tools/vice_testdata/build.py und tools/vice_testdata/expected.py: Sollwerte bei `expect_error` nach dem Ergebnis von T003 (research.md D7). `scenario_values.install_mode`/`installs` schreiben (data-model.md „Sollwerte“). Vergleich der Sollwerte mit `Scenario.partitions` wie bisher.
- [X] T026 [P] [US2] Szenariodateien tools/vice_testdata/scenarios/altes_system.toml und tools/vice_testdata/scenarios/neuinstallation_abgebrochen.toml nach contracts/files.md. `expected_hints` zunächst nach contracts/app.md, bei `neuinstallation_abgebrochen` nach dem ersten Bau aus der Auswertung übernehmen und prüfen, dass jeder Hinweis erklärbar ist (research.md R3).
- [X] T027 [US2] `build altes_system` und `build neuinstallation_abgebrochen` ausführen (quickstart.md B, VICE im Hintergrund mit `python3 -u`, nur eigene Prozesse beenden). Ein zweiter Lauf muss `UNVERÄNDERT` melden. Ergebnisse und Laufzeiten als Nachtrag in specs/026-vice-altes-system/research.md.
- [X] T028 [US2] Tests mit den echten Abbildern in tests/test_real_images.py:
  - `altes_system`: X = 384, Partitionen wie `c64.partitions` (SYSTEM, ALT), `further_x_blocks == (4096,)`, `DiskNote` und Log-Hinweis vorhanden, keine Fehler, nur erwartete Hinweise.
  - `neuinstallation_abgebrochen`: X = 384, Hinweis zur verworfenen Systempartition und zur weiteren Signatur, kein Absturz, Sollwerte wie gelesen.
  - Abdeckungstest für beide.
- [X] T029 [US2] Bisherige Szenarien prüfen (quickstart.md C): `build leer` und `build geloescht` melden `UNVERÄNDERT`.

**Checkpoint**: US2 und US3 sind mit echten Abbildern belegt (SC-002, SC-003).

---

## Phase 5: User Story 4 – Startblock an der Obergrenze (Priority: P3)

**Goal**: echtes Abbild mit X = 32640.

**Independent Test**: quickstart.md B (`start_max`).

- [X] T030 [P] [US4] tools/vice_testdata/scenarios/start_max.toml nach research.md D8 (32 MiB, `start_block = 32640`, zwei kleine Partitionen, `expected_hints = []`).
- [X] T031 [US4] `build start_max` ausführen und ein zweites Mal mit Erwartung `UNVERÄNDERT`. Laufzeit des Einstellens des Startblocks als Nachtrag in specs/026-vice-altes-system/research.md.
- [X] T032 [US4] Test in tests/test_real_images.py: `start_max` mit X = 32640, Partitionen wie `$=P`, `further_x_blocks == ()`, Log ohne Fehler und nur mit erwarteten Hinweisen.

---

## Phase 6: Abschluss

- [X] T033 [P] tools/vice_testdata/README.md: Format `[[install]]`/`install_mode`, Installationsmodus und Klickpunkt `install_item`, die drei neuen Szenarien, Befunde R1–R4 kurz zusammengefasst (FR-013).
- [X] T034 [P] docs/OFFENE_PUNKTE.md:
  - Die Punkte „Startblock an der Obergrenze 32640“ und „altes System unterhalb eines neu installierten Systems“ abhaken, mit Datum und Verweis auf Spec 026.
  - Befunde eintragen: HD-DOS nimmt die niedrigste Signatur, `create sys` mit `N` scheitert, Installationsmodus über das Menü.
  - Den Punkt „Ausreißer bei der Laufzeit“ nur ergänzen, falls neue Beobachtungen dazukamen.
- [X] T035 Ganze Testsuite: `.venv/bin/python -m pytest -q --durations=10`. Alle Tests müssen grün sein, die Laufzeit darf höchstens 10 s über dem Wert aus T004 liegen (SC-005). Jede neue `.dhd.xz` darf höchstens 1 MiB groß sein (SC-004). Die Signatursuche in `gross` darf höchstens 0,1 s länger dauern als vor der Änderung (plan.md, Performance Goals; Messung vorher in T004).
- [X] T036 GUI-Stichprobe nach quickstart.md D mit `altes_system`: Grafik, Partitionen und Reiter „Analyse“.
- [X] T037 Spec-Status in specs/026-vice-altes-system/spec.md auf „Implemented“ setzen, Abweichungen vom Plan in research.md nachtragen.

---

## Dependencies & Execution Order

- Phase 1 ist erledigt.
- Phase 2 (T003, T004) vor allem anderen; T003 wird erst in T025 gebraucht, T004 vor T008.
- US3 (T005–T013) vor US2 (T014–T029): Das Scrubben (T022) und `evaluate` (T012) brauchen `further_x_blocks`.
- In US2: T019 vor T023–T026; T020 und T021 vor T024; T022 vor T027; T023–T026 vor T027; T027 vor T028.
- US4 (T030–T032) nach Phase 3 (Auswertung von `further_x_blocks`), unabhängig von US2. T031 läuft nach T027, weil VICE-Läufe nacheinander laufen.
- Phase 6 zum Schluss.

## Parallel Example: User Story 3

```text
T005 tests/test_dhd_analysis.py
T006 tests/test_disk_set.py
T007 tests/test_analysis_log.py
```

## Parallel Example: User Story 2

```text
T014–T018 (Tests, alle in tests/test_vice_testdata_units.py: nacheinander schreiben, aber unabhängig von der Implementierung)
T020 tools/vice_testdata/config.py  |  T026 Szenariodateien
```

## Implementation Strategy

- **MVP**: Phase 3 (US3). Die Anwendung erkennt weitere Signaturen, belegt mit synthetischen Abbildern. Das ist schon ohne VICE nutzbar.
- Danach US2 mit echten Abbildern, dann US4 als kleiner Nachtrag.
- Nach jedem Checkpoint die ganze Testsuite laufen lassen. Commit nur auf ausdrücklichen Wunsch (CLAUDE.md).
