---

description: "Task list for feature 021"
---

# Tasks: Testdaten-Generator mit VICE

**Input**: Design documents from `/specs/021-vice-testdaten-generator/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/cli.md, contracts/files.md, contracts/test-fixture.md, quickstart.md

**Tests**: Ja. FR-027a, FR-029, FR-029a, FR-030 und FR-031 verlangen automatische Tests. Alle Teile des Werkzeugs, die ohne VICE laufen, bekommen pytest-Tests. Die Abläufe mit VICE werden nicht automatisch getestet (FR-003). Sie werden manuell nach quickstart.md geprüft.

**Organization**: Die Aufgaben sind nach User Story gruppiert. Phase 3 (US3) kommt vor US1, weil der Ablauf `build` das Scrubben braucht. Beide sind P1.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: kann parallel laufen (andere Datei, keine offene Abhängigkeit)
- **[Story]**: zugehörige User Story (US1–US5)

---

## Phase 1: Setup

**Purpose**: Paketgerüst und Testumgebung

- [X] T001 Paketgerüst anlegen:
  - leeres `tools/__init__.py`
  - `tools/vice_testdata/__init__.py` mit Modul-Docstring (Verweis auf Spec 021, „nicht Teil der Anwendung“)
  - `tools/vice_testdata/__main__.py`, das `cli.main()` aufruft
  - leere Module mit Docstring: `cli.py`, `config.py`, `scenario.py`, `monitor.py`, `screen.py`, `xdisplay.py`, `session.py`, `hdtools.py`, `expected.py`, `evaluate.py`, `scrub.py`, `manifest.py`, `build.py`
  - Ordner `tools/vice_testdata/scenarios/`
- [X] T002 `pythonpath = ["."]` in `[tool.pytest.ini_options]` ergänzen, damit die Tests `tools.vice_testdata` importieren können (research.md R1), in pyproject.toml
- [X] T003 [P] Ordner `test_data/real/` anlegen, mit einem `manifest.json` im Format von contracts/files.md (`"format": 1`, leeres `scenarios`), in test_data/real/manifest.json

---

## Phase 2: Foundational (blockiert alle Stories)

**Purpose**: Auswertung ohne Qt, Erlaubnisliste und Manifest. US1, US2, US3 und US4 bauen darauf auf. Die Module bleiben mit Python 3.10 importierbar und importieren kein `tomllib` (research.md R1).

- [X] T004 [P] Tests für `evaluate(path)` in tests/test_vice_testdata_units.py:
  - Mit synthetischen Abbildern aus `tests/lun_fixtures.py` (Signatur bei X = 0, Partitionen, Laufwerkstabelle) liefert `evaluate` dieselben Partitionen, Slots und Hinweise wie `analyse()` in `tests/test_analysis_log.py`.
  - Zwei gleiche Dateien in verschiedenen Ordnern liefern ein gleiches `Evaluation` (data-model.md `Evaluation`: keine Pfade, keine Zeitstempel).
  - Bei einer Datei ohne Signatur sind `Evaluation.x_blocks` None und `Evaluation.partitions` leer.
  - `Evaluation.table_sector_offsets` und `Evaluation.system_partition_end` stimmen mit der Lage der Tabelle und der Systempartition überein.
- [X] T005 [P] `evaluate(dhd_path) -> Evaluation` umsetzen, mit den Feldern aus data-model.md `Evaluation.x_blocks`, `Evaluation.config_fields`, `Evaluation.slots`, `Evaluation.partition_status`, `Evaluation.partitions`, `Evaluation.disks`, `Evaluation.log_entries`, `Evaluation.table_sector_offsets` und `Evaluation.system_partition_end`, in tools/vice_testdata/evaluate.py:
  - Die Schrittfolge entspricht `MainWindow._show_disk_set`: `find_cmd_hd_signature` → `read_config_block`/`parse_dev_block` → `read_drive_map` → `read_partition_table` mit `available_end_bytes` → `build_disk_layouts` → `split_partitions`.
  - Das Log entsteht über `ProjectFileManager` mit einem Sperr-Backend, das nichts sperrt, und `build_open_log` (research.md R10).
  - Der Docstring weist darauf hin, dass Änderungen an `_show_disk_set` hier nachzuziehen sind.
- [X] T006 [P] Tests für die Erlaubnisliste in tests/test_scrub.py:
  - `keep_list` liefert für ein synthetisches Abbild mit X = 0 und mit X = 384 den Konfigurationsblock `$400–$5FF` relativ zu X·512 sowie je Tabellensektor 256 Byte, jeweils mit Bezeichnung (data-model.md `KeptRange.what`).
  - Zusammenhängende Bereiche werden zusammengefasst.
  - Ein Hilfsaufruf `zero_except(data, start, end, keep)` liefert `ZeroRange`-Einträge mit exklusivem Ende (data-model.md `ZeroRange.start`, `ZeroRange.end`).
- [X] T007 [P] `KeptRange`, `ZeroRange` und `ScrubResult` als frozen Dataclasses umsetzen (data-model.md `KeptRange.file`, `KeptRange.start`, `KeptRange.end`, `KeptRange.what`, `ZeroRange.file`, `ZeroRange.start`, `ZeroRange.end`, `ScrubResult.zero_ranges`, `ScrubResult.kept_ranges`, `ScrubResult.sha256_before`, `ScrubResult.sha256_after`), dazu `keep_list(evaluation, x_blocks)` und `zero_except(...)` (research.md R9), in tools/vice_testdata/scrub.py
- [X] T008 [P] Tests für das Manifest in tests/test_vice_testdata_units.py:
  - Lesen und Schreiben im Format von contracts/files.md mit sortierten Schlüsseln, Einrückung 2 und Zeilenumbruch am Ende.
  - Erneutes Schreiben eines unveränderten Eintrags ist byte-identisch.
  - Ein Eintrag ohne Pflichtfeld wird abgelehnt.
  - `diff_ranges(a, b)` fasst abweichende Bytes zu höchstens 20 aufgezählten Bereichen zusammen.
- [X] T009 [P] `ManifestEntry` umsetzen (data-model.md `ManifestEntry.scenario`, `ManifestEntry.description`, `ManifestEntry.vice_version`, `ManifestEntry.created`, `ManifestEntry.image`, `ManifestEntry.size_bytes`, `ManifestEntry.sha256_raw`, `ManifestEntry.sha256_scrubbed`, `ManifestEntry.zero_ranges`, `ManifestEntry.deviations`, `ManifestEntry.rebuild_difference`), dazu `Manifest` (data-model.md `Manifest.format`, `Manifest.scenarios`) mit `load`/`dump`, `write_json_stable(path, data)` mit atomarem Schreiben über `*.tmp` und `os.replace`, sowie `diff_ranges` (research.md R11), in tools/vice_testdata/manifest.py

**Checkpoint**: Die Auswertung ohne Qt, die Erlaubnisliste und das Manifest sind ohne VICE getestet.

---

## Phase 3: User Story 3 – Kein HD-DOS-Code im Repository (Priority: P1)

**Goal**: Ein erzeugtes Abbild wird so gescrubbt, dass außer den erlaubten Strukturen der Systembereich nur Nullbytes enthält, die Auswertung gleich bleibt und das Ergebnis belegt ist.

**Independent Test**: `scrub_generated` auf ein synthetisches Abbild mit Systempartition und gefülltem Systembereich anwenden. Außerhalb der Erlaubnisliste stehen bis zum Ende der Systempartition nur Nullbytes, die Benutzerpartitionen bleiben unverändert, und `evaluate` ist vorher und nachher gleich.

- [X] T010 [P] [US3] Tests in tests/test_scrub.py:
  - `scrub_generated(raw, dest)` nullt `[0, Evaluation.system_partition_end)` ohne `keep_list` (data-model.md `Evaluation.system_partition_end`).
  - Bytes in Benutzerpartitionen bleiben erhalten.
  - `evaluate(raw) == evaluate(dest)`.
  - Ein zweiter Scrub des Ergebnisses ist byte-identisch.
  - Fällt `evaluate` nach dem Scrub anders aus (simuliert durch eine Erlaubnisliste ohne Tabellensektor), gibt es einen `ScrubError`, und `dest` existiert nicht.
- [X] T011 [US3] `scrub_generated(raw_path, dest_path) -> ScrubResult` umsetzen, in tools/vice_testdata/scrub.py:
  - Nullbereiche wie in research.md R9.
  - Danach `evaluate` auf roh und gescrubbt mit gleichem Dateinamen in getrennten Ordnern vergleichen. Bei Ungleichheit `ScrubError` auslösen und nichts schreiben (FR-023).
  - SHA-256 vorher und nachher berechnen.
- [X] T012 [P] [US3] `pack_xz(src, dest)` mit `lzma.FORMAT_XZ`, `CHECK_CRC64` und `preset=9` sowie `unpack_xz` umsetzen (contracts/files.md „Abbild“), in tools/vice_testdata/manifest.py
- [X] T013 [US3] Prüfung „Ablage enthält keinen Code“ umsetzen, in tools/vice_testdata/manifest.py:
  - Funktion `verify_entry(real_dir, entry)` prüft die SHA-256 der entpackten Datei gegen `ManifestEntry.sha256_scrubbed`.
  - Sie prüft, dass alle `ManifestEntry.zero_ranges` nur Nullbytes enthalten (data-model.md `ManifestEntry.sha256_scrubbed`, `ManifestEntry.zero_ranges`).
  - `build` (US1) nutzt sie vor dem Ablegen, die Tests (US2) nutzen sie ebenfalls.

**Checkpoint**: Scrubben und Prüfen der Ablage funktionieren ohne VICE.

---

## Phase 4: User Story 1 – Ein Szenario als echtes Abbild erzeugen (Priority: P1) 🎯 MVP

**Goal**: `python -m tools.vice_testdata build <szenario>|--all` erzeugt ohne Eingriff Abbild, Sollwerte und Manifesteintrag unter `test_data/real/`.

**Independent Test**: quickstart.md C (`build leer`) und D (`build --all` zweimal, beim zweiten Lauf `UNVERÄNDERT`).

### Tests für User Story 1 (ohne VICE)

- [X] T014 [P] [US1] Tests für Szenarien in tests/test_vice_testdata_units.py, über `scenario_from_dict` mit fertigen dicts und ohne `importorskip`:
  - gültige Angaben laut contracts/files.md
  - Fehler mit Datei und Feld für: unbekannter Typ (data-model.md `ScenarioPartition.type`), doppelte bzw. außerhalb liegende Nummer (`ScenarioPartition.number`), zu langer bzw. unzulässiger Name (`ScenarioPartition.name`), `blocks` bei Nicht-Native bzw. kein Vielfaches von 256 (`ScenarioPartition.blocks`), Größe kein Vielfaches von 512 (`Scenario.image_size_bytes`), leere Beschreibung (`Scenario.description`)
  - `image_size = "32 MiB"` ergibt 33554432
  - Der Name kommt aus dem Dateinamen (`Scenario.name`).
  - Alle vier Dateien in `tools/vice_testdata/scenarios/` laden fehlerfrei. Nur dieser Test braucht `tomllib` und hat deshalb einen Skip mit der Bedingung `sys.version_info < (3, 11)` und dem Grund „Werkzeug benötigt Python ≥ 3.11“ (SC-002).
- [X] T015 [P] [US1] Tests für die Bildschirmumwandlung in tests/test_vice_testdata_units.py:
  - Bildschirmcodes 0–63 → Text, inverse Zeichen (Bit 7) werden erkannt und getrennt markiert, 25 Zeilen zu 40 Zeichen, Leerzeichen am Zeilenende entfernt.
  - `wait_for` mit einer Schein-Quelle erfüllt nach n Abfragen bzw. wirft nach Zeitgrenze `ScreenTimeout` mit dem letzten Bildschirmtext.
- [X] T016 [P] [US1] Tests für `parse_basic_listing` in tests/test_vice_testdata_units.py:
  - Ein von Hand gebautes BASIC-Verzeichnisprogramm ab `$0801` mit Kopfzeile, drei Partitionen (Zeilennummer = Nummer, Name in Anführungszeichen, Typtext) und Abschlusszeile ergibt drei `C64Partition` (data-model.md `C64Partition.number`, `C64Partition.name`, `C64Partition.type_text`).
  - Eine Liste mit 255 Einträgen wird vollständig zerlegt.
  - Ein unbekannter Typtext löst beim Zuordnen über `TYPE_TEXTS` einen Fehler aus.
  - `expected.json` wird stabil und reproduzierbar geschrieben (contracts/files.md), mit getrennten Abschnitten `c64` und `scenario_values` (FR-020).
- [X] T017 [P] [US1] Tests für Einstellungen in tests/test_vice_testdata_units.py, über `settings_from_dict` mit fertigen dicts und ohne `importorskip`:
  - Umgebungsvariablen überschreiben die Werte aus der Datei, z. B. `CMDPS_VICE_HD_SYSTEM_SYSTEM_DISK` und `CMDPS_VICE_CLICK_DRIVE_LED="500,670"` (data-model.md `Settings.system_disk`, `Settings.click_drive_led`).
  - Klickpunkte außerhalb 1024×768 werden abgelehnt (`Settings.click_config_item`).
  - `Settings.workdir` innerhalb des Repos wird abgelehnt.
  - Bei leerem dict gelten die Vorgaben.

### Umsetzung für User Story 1

- [X] T018 [P] [US1] `Settings` umsetzen (data-model.md `Settings.x64sc`, `Settings.vice_version_expected`, `Settings.user_rom_dir`, `Settings.system_disk`, `Settings.system_disk_drive_type`, `Settings.xvfb`, `Settings.workdir`, `Settings.click_drive_led`, `Settings.click_config_item`, `Settings.repo_root`), dazu `settings_from_dict(data, env)` ohne `tomllib` und `load_settings(path, env=os.environ)`, das `tomllib` erst beim Aufruf importiert, mit Umgebungsvariablen und `CMDPS_VICE_TESTDATA_CONFIG` sowie die Unterordner `raw/`, `diag/`, `vice-config/` und `tmp/` (research.md R12), in tools/vice_testdata/config.py
- [X] T019 [P] [US1] `Scenario`, `ScenarioPartition`, `scenario_from_dict(data, name, source)` ohne `tomllib`, `load_scenario(path)` (importiert `tomllib` erst beim Aufruf), `load_all(dir)` und `ScenarioError(datei, feld, grund)` umsetzen (data-model.md `Scenario.name`, `Scenario.description`, `Scenario.image_size_bytes`, `Scenario.partitions`, `Scenario.expected_hints`, `Scenario.expect_beyond_end`, `ScenarioPartition.number`, `ScenarioPartition.name`, `ScenarioPartition.type`, `ScenarioPartition.blocks`), in tools/vice_testdata/scenario.py
- [X] T020 [P] [US1] Die vier Szenarien anlegen (research.md R13; Format contracts/files.md):
  - `leer.toml`: 32 MiB, keine Partitionen, `expected_hints = []`
  - `alle_typen.toml`: je ein Typ, Anlegen außer der Reihe
  - `volle_tabelle.toml`: 254 × Native mit 256 Blöcken, Namen `P001`–`P254`
  - `hinter_dateiende.toml`: 4 MiB, Native mit 4096 Blöcken, dann 1581, `expect_beyond_end = true`, `expected_hints` mit einem Teiltext des Log-Eintrags für „reicht über das Dateiende“ (data-model.md `Scenario.expected_hints`)

  Alle in tools/vice_testdata/scenarios/.
- [X] T021 [P] [US1] Bildschirmcodes → Text mit Markierung inverser Zeichen sowie `wait_for(read, predicate, timeout, what)` mit 0,1-s-Takt und `ScreenTimeout(text)` umsetzen (research.md R4), in tools/vice_testdata/screen.py
- [X] T022 [P] [US1] `C64Partition` (data-model.md `C64Partition.number`, `C64Partition.name`, `C64Partition.type_text`), `parse_basic_listing(ram, start=0x0801)`, `TYPE_TEXTS` (zunächst `SYS`, Rest beim ersten Lauf von `alle_typen` bestätigen, research.md R6) sowie `build_expected(scenario, drive_status, partitions)` mit den Feldern data-model.md `Expected.c64.drive_status`, `Expected.c64.partitions`, `Expected.scenario.partitions`, `Expected.scenario.expected_hints`, `Expected.deviations` umsetzen, in tools/vice_testdata/expected.py
- [X] T023 [P] [US1] Binary-Monitor-Client umsetzen, in tools/vice_testdata/monitor.py:
  - `Monitor(port, timeout)` mit Verbindungsversuchen bis zur Zeitgrenze
  - Befehle `call(cmd, body)` (überspringt Ereignisse mit `$FFFFFFFF`), `mem_get(start, end, memspace=0)`, `feed(text)` (RETURN als `\r`), `resume()`, `info()` (VICE-Version) und `quit()`
  - `free_port()` (research.md R3)
- [X] T024 [P] [US1] X-Server-Teil umsetzen, in tools/vice_testdata/xdisplay.py:
  - Kontextmanager `XServer(settings)`: freie Bildschirmnummer, `Xvfb :n -screen 0 1024x768x24 -nolisten tcp` mit `start_new_session=True`, Warten bis der Socket da ist.
  - Beim Verlassen: `SIGTERM` an die eigene Prozessgruppe, nach 3 s `SIGKILL`.
  - `screenshot(path)`: PNG über `XGetImage` und `zlib`.
  - `click(x, y)`: über `XTestFakeMotionEvent` und `XTestFakeButtonEvent`, Bibliotheken per `ctypes` (research.md R2, R7).
- [X] T025 [US1] `ViceSession` umsetzen (data-model.md „Laufzeitobjekte“), in tools/vice_testdata/session.py:
  - eigenes `XDG_CONFIG_HOME` mit `vice/vicerc` (`Window0*`, Sound `dummy`)
  - Start ohne `-default` mit `-warp -drive8type 4844 -drive8truedrive -drive8fixedsize 0 -8 <abbild>`, optional `-drive9type <1541|1581> -9 <system-disk>`, `-binarymonitor`, `DISPLAY=:n` und ohne `WAYLAND_DISPLAY`
  - bis zu drei Startversuche bei belegtem Port
  - `wait_ready()`, `type_and_wait(keys, expect, timeout)` und `screen()`
  - `quit()` über `$BB`, Aufräumen der Prozessgruppe in `__exit__`, auch bei `KeyboardInterrupt` (FR-017)
- [X] T026 [US1] HD-DOS-Installation und Auslesen umsetzen (research.md R5, R8), in tools/vice_testdata/hdtools.py:
  - `install_dos(session)` über `create sys` von Gerät 9: RETURN, RETURN, `Y`, Warten auf „PRESS RESET ON HD“.
  - `drive_status(session)`: BASIC-Zeile mit `OPEN15,8,15:INPUT#15` → `73, CMD HD DOS V1.92`.
  - `read_partition_dir(session)`: `LOAD"$=P",8`, Speicher `$0801` bis Zeiger `$2D/$2E` lesen, `parse_basic_listing`, Abgleich mit dem `LIST`-Bildschirm.
  - Gerät 30 nie verwenden.
- [X] T027 [US1] Konfigurationsmodus und Anlegen umsetzen (research.md R7, R8), in tools/vice_testdata/hdtools.py:
  - `enter_config_mode(session, xserver, settings, diag)`:
    - Bildschirmfoto, Klick auf `Settings.click_drive_led`, Bildschirmfoto, Klick auf `Settings.click_config_item`, Bildschirmfoto.
    - HD-Tools laden und starten.
    - Bei „HD IS NOT SET FOR RE-CONFIGURATION“ `ConfigModeError` mit Diagnosepfad auslösen (FR-014).
  - `create_partition(session, partition)`: Menüpunkt 4, feste Feldfolge Nummer → Typ → Blöcke → Name mit `+`/`-`/RETURN, Feldwerte aus dem Bildschirmtext prüfen, `Y` auf „WRITE NEW TABLE“, Taste zurück ins Hauptmenü.
- [X] T028 [US1] Ablauf je Szenario umsetzen (data-model.md „Build-Ablauf“), in tools/vice_testdata/build.py:
  - Ausgangsdatei mit `Scenario.image_size_bytes` genullt in `<workdir>/raw/` anlegen.
  - Je Schritt ein frisches VICE (FR-015): Installation → Anlegen (falls Partitionen) → Auslesen (Status, `$=P`, `info()`).
  - Weicht die von `info()` gemeldete Version von `Settings.vice_version_expected` ab, eine Warnung ausgeben und trotzdem weitermachen (Edge Case „Abweichende VICE-Version“).
  - Bei `Scenario.expect_beyond_end` prüfen, ob die letzte Partition über das Dateiende reicht (FR-008).
  - `scrub_generated` und `verify_entry` aufrufen.
  - Mit der Vorfassung vergleichen: identisch → `UNVERÄNDERT`, Manifest unverändert; abweichend → Warnung mit `diff_ranges`, `ManifestEntry.rebuild_difference` setzen (FR-025a; data-model.md `ManifestEntry.rebuild_difference`, `ManifestEntry.created`).
  - Atomar ablegen: `.dhd.xz` und `expected.json` über `*.tmp` und `os.replace`, Manifest zuletzt (FR-025).
  - Bei jedem Fehler Bildschirmtext und Bildschirmfoto nach `<diag>` schreiben; `test_data/real/` bleibt unverändert.
  - Kein Rohabbild unter `test_data/` (FR-024).
- [X] T029 [US1] Kommandozeile laut contracts/cli.md umsetzen, in tools/vice_testdata/cli.py:
  - `build <namen…>|--all|--list`, `--diag`
  - Ohne Argumente oder mit `--help` erscheint die Hilfe mit allen Befehlen (FR-002).
  - Ausgabe je Schritt mit Dauer und Abschlusszeilen `OK`/`UNVERÄNDERT`/`FEHLER`
  - Bei `--all` laufen die übrigen Szenarien nach einem Fehlschlag weiter.
  - Exit-Codes 0/1/2/130.
  - Vor dem ersten VICE-Start werden alle Szenarien und Voraussetzungen geprüft.
- [X] T030 [US1] Erster Durchstich nach quickstart.md C: `python -m tools.vice_testdata build leer` ausführen und dabei prüfen:
  - ob VICE `Window0*` ohne Fenstermanager beachtet (research.md R7; Ergebnis in research.md nachtragen)
  - Prozesse aufgeräumt
  - Rohabbild unter `<workdir>/raw/`
  - die erwarteten Hinweise von `leer` anhand des Logs des ersten Laufs bestätigen bzw. in `leer.toml` nachtragen

  Ergebnis: test_data/real/leer.dhd.xz, leer.expected.json, manifest.json
- [X] T031 [US1] `build alle_typen` und `build hinter_dateiende` ausführen:
  - Typtexte aus `$=P` in `TYPE_TEXTS` eintragen und in research.md R6 dokumentieren.
  - Klickpunkte bestätigen, ggf. Vorgaben anpassen.
  - Fehlschlag gezielt prüfen nach quickstart.md E (falscher Klickpunkt → Abbruch mit PNG).
  - Abbruch prüfen nach quickstart.md F.

  Dateien: tools/vice_testdata/expected.py, test_data/real/
- [X] T032 [US1] `build volle_tabelle` ausführen und die Laufzeit messen (research.md R13, SC-001). Bei Überschreitung die Eingabefolge je Partition bündeln. Danach `build --all` zweimal hintereinander: Der zweite Lauf meldet viermal `UNVERÄNDERT` (SC-010). Abweichende Bereiche ggf. in `scrub_generated` zusätzlich nullen und in research.md R11 dokumentieren. Dateien: tools/vice_testdata/hdtools.py, tools/vice_testdata/scrub.py, test_data/real/

**Checkpoint**: Alle vier Szenarien sind eingecheckt, reproduzierbar und gescrubbt.

---

## Phase 5: User Story 2 – Tests laufen mit echten Abbildern statt mit Skips (Priority: P1)

**Goal**: Die Testsuite nutzt die eingecheckten Abbilder ohne VICE, und die acht Skips zu `empty_x64sc_.dhd` entfallen.

**Independent Test**: quickstart.md A. `pytest -rs` zeigt nur die drei Skips zu `drive56/`.

- [X] T033 [P] [US2] Test-Hilfe laut contracts/test-fixture.md umsetzen, nur mit `json`, `lzma` und `hashlib`, in tests/real_images.py:
  - `REAL_DIR`, `scenario_names()`, `manifest_entry(name)`, `expected(name)`
  - `unpack(name, target_dir)` mit SHA-256-Prüfung gegen `ManifestEntry.sha256_scrubbed`, schreibt nie in `test_data/`
- [X] T034 [US2] Fixture `real_image`, eine Fabrik mit Funktions-Scope, mit `.path`, `.expected` und `.manifest`; ein unbekannter Name führt zu `pytest.fail`. In tests/conftest.py.
- [X] T035 [US2] Tests in tests/test_real_images.py, parametrisiert über `scenario_names()`:
  - (a) Partitionen aus `evaluate` gegen `expected["c64"]["partitions"]`: Anzahl, Reihenfolge, Nummer, Name, Typ über `TYPE_TEXTS` (FR-029).
  - (b) Signatur gefunden, Konfigurationsblock gelesen, Laufwerkstabelle mit Endmarke; Log ohne Stufe „Fehler“; die Einträge der Stufe „Hinweis“ und `scenario_values.expected_hints` eins zu eins über Teiltexte zuordnen (FR-029a, data-model.md `Scenario.expected_hints`). Bei einem Fehlschlag nennt die Meldung die übrigen Einträge und die übrigen erwarteten Texte.
  - (c) `verify_entry` für jedes Abbild (FR-030).
  - (d) Manifest und Dateien in `test_data/real/` passen gegenseitig zusammen; die Liste ist nicht leer.
- [X] T036 [P] [US2] Drei Tests in tests/test_main_window.py auf `real_image` umstellen (research.md R15), jeweils ohne `pytest.skip`:
  - `test_empty_x64sc_table_matches_dirmaster_reference` → `alle_typen`, Zeilen gegen `expected.json`
  - `test_empty_x64sc_last_partition_is_marked_as_truncated` → `hinter_dateiende`
  - `test_empty_x64sc_shows_a_shortened_not_stored_area` → `hinter_dateiende`, Tabellenende aus dem Konfigurationsblock statt 8388607

  Tests sinnvoll umbenennen, Konstante bzw. Kommentar zu `empty_x64sc_.dhd` entfernen.
- [X] T037 [P] [US2] In tests/test_disk_set.py umstellen:
  - `test_real_empty_x64sc_drive_map_ends_at_table_end` → `leer`
  - `test_real_empty_x64sc_layout` → `hinter_dateiende`

  X aus `evaluate` statt fest 384, `EMPTY_X64SC` entfernen.
- [X] T038 [P] [US2] Den Test bei Zeile 390 in tests/test_partition_table.py auf `alle_typen` umstellen, mit Werten aus `expected.json` (R15).
- [X] T039 [P] [US2] `test_real_empty_x64sc` in tests/test_analysis_log.py auf `leer` umstellen: Endmarke in Slot 1, Slots 2–55 hinter der Endmarke, Tabellenende aus dem Konfigurationsblock.
- [X] T040 [P] [US2] `test_real_empty_x64sc_config_block` in tests/test_dev_block.py auf `leer` umstellen: Endmarke in Slot 1, Geräteadresse 12. `EMPTY_X64SC` entfernen; die `drive56`-Tests bleiben unverändert (FR-032).
- [X] T041 [US2] Den Eintrag `test_data/empty_x64sc_.dhd` samt Kommentar aus .gitignore entfernen (FR-031). *Umsetzung: Der Eintrag bleibt mit geändertem Kommentar stehen, damit die lokale 32-MiB-Datei nicht als neue Datei erscheint und versehentlich eingecheckt wird; die Tests brauchen sie nicht mehr.* Danach mit vorübergehend umbenannter lokaler `test_data/empty_x64sc_.dhd` `pytest -rs` ausführen: Übersprungen sind nur die drei `drive56`-Tests (SC-002). Die Datei danach wieder auf ihren ursprünglichen Namen zurückbenennen. Die Laufzeit mit `--durations` und die Größe von `test_data/real/*.xz` prüfen (SC-005).

**Checkpoint**: Die Testsuite läuft ohne Skips für `empty_x64sc_.dhd`.

---

## Phase 6: User Story 4 – Community-Abbilder scrubben (Priority: P2)

**Goal**: `python -m tools.vice_testdata scrub <quelle> <ziel>` erzeugt aus einem fremden Abbild samt LUN-Dateien eine gescrubbte Kopie, die nur die Strukturen enthält.

**Independent Test**: quickstart.md G und `tests/test_scrub.py`.

- [X] T042 [P] [US4] Tests in tests/test_scrub.py (FR-027a):
  - Kopie von `test_data/drive56.dhd` nach `tmp_path`, `scrub_community` in einen zweiten Ordner: Die Quelle ist byte-identisch zu vorher, das Ziel gleich groß, `evaluate` gleich, außerhalb von `keep_list` nur Nullbytes.
  - Ein synthetischer Satz mit zwei LUN-Dateien ergibt LUN-Kopien gleicher Größe, die vollständig genullt sind.
  - Eine Datei ohne Signatur, ein Ziel gleich der Quelle und ein vorhandenes Ziel ohne `force` führen zum Abbruch ohne geschriebene Dateien.
  - Ein zweiter Scrub ist identisch.
- [X] T043 [US4] `scrub_community(source_dhd, dest_dir, force=False, xz=False) -> ScrubResult` umsetzen (research.md R9; data-model.md `ScrubResult.zero_ranges`, `ScrubResult.kept_ranges`, `ScrubResult.sha256_before`, `ScrubResult.sha256_after`), in tools/vice_testdata/scrub.py:
  - LUN-Dateien über `find_lun_files`.
  - Alle Dateien zuerst in einen temporären Ordner schreiben, `evaluate` vorher und nachher vergleichen, erst dann in den Zielordner verschieben (FR-026, FR-027).
- [X] T044 [US4] Befehl `scrub <quelle> <ziel> [--xz] [--force]` mit Bericht laut contracts/cli.md (erhaltene Bereiche mit Bezeichnung, Nullbereiche, Prüfsummen, „Auswertung vorher = nachher: ja“) und Exit-Code 2 bei Abbruch umsetzen, in tools/vice_testdata/cli.py

**Checkpoint**: Das Scrub-Werkzeug für Community-Abbilder ist fertig und ohne VICE getestet.

---

## Phase 7: User Story 5 – Werkzeug einrichten und verstehen (Priority: P3)

**Goal**: Voraussetzungen werden vor dem VICE-Start vollständig geprüft, und eine README erklärt alles Nötige.

**Independent Test**: quickstart.md B (fehlende System-Disk → Meldung mit Pfad und Abhilfe, Exit-Code 2, kein VICE).

- [X] T045 [P] [US5] Tests für `check_prerequisites` in tests/test_vice_testdata_units.py:
  - Mit Einstellungen auf nicht vorhandene Dateien entsteht je fehlender Voraussetzung (x64sc, Xvfb, jede ROM-Datei aus research.md R12, System-Disk) ein `Problem` mit `what`, `path` und `hint`.
  - Sind alle Dateien als Platzhalter vorhanden, ist die Liste leer. Die Prüfung von libX11 bzw. libXtst ist dabei per monkeypatch ersetzt.
  - Ungültiger Wert für `Settings.system_disk_drive_type` (data-model.md).
- [X] T046 [US5] `check_prerequisites(settings) -> list[Problem]` (data-model.md `Problem.what`, `Problem.path`, `Problem.hint`) umsetzen, in tools/vice_testdata/config.py:
  - Programme, ROM-Dateien unter `Settings.user_rom_dir`, `Settings.system_disk`, Bibliotheken über `ctypes.util.find_library`.
  - Die Versionswarnung (Abweichung von `Settings.vice_version_expected`) gibt `build` nach `info()` aus.
  - In `cli.py` vor dem ersten VICE-Start aufrufen; bei Problemen alle einzeln melden, Exit-Code 2 (FR-005).
- [X] T047 [US5] README schreiben (FR-033), in tools/vice_testdata/README.md:
  - Zweck, Voraussetzungen (VICE 3.9, ROM-Dateinamen, System-Disk mit HD-DOS 1.92 und HD-Tools 1.12, Xvfb, libX11/libXtst, Python ≥ 3.11)
  - Einstellungsdatei mit allen Schlüsseln und Umgebungsvariablen (contracts/files.md)
  - Befehle `build` und `scrub` (contracts/cli.md)
  - Szenario-, Sollwert- und Manifestformat
  - Scrub-Regeln (Erlaubnisliste)
  - Stolpersteine: Konfigurationsmodus nur über das Menü, Klickpunkte prüfen, kein Gerät 30, kein Laufwerks-Reset über den Monitor, `-hotkeyfile` nur ohne `-default`, eigener `XDG_CONFIG_HOME`, Aufräumen nach `kill`
  - Hinweis auf die Lizenzlage

**Checkpoint**: Ein neuer Entwickler kann das Werkzeug einrichten (SC-009).

---

## Phase 8: Polish & Cross-Cutting

- [X] T048 [P] In die Liste „Jede Änderung an der Auswertung muss das Analyse-Log mitziehen“ einen Punkt aufnehmen: Die Schrittfolge in `tools/vice_testdata/evaluate.py` (und `analyse()` in `tests/test_analysis_log.py`) muss bei Änderungen an `MainWindow._show_disk_set` nachgezogen werden (plan.md Constitution Check). Datei: CLAUDE.md
- [X] T049 [P] docs/OFFENE_PUNKTE.md aktualisieren (FR-032, FR-034):
  - Erledigte Teile von „Reale Testdaten über VICE erzeugen“ abhaken.
  - Offen bleiben: gelöschte Partitionen und Lücken, Plattengrößen, Startversatz X ≠ 0, mehrere LUNs/IDs mit Löschfehler, Gegenprüfung der synthetischen Fixtures, Mutationstests.
  - Neuer Punkt: „drive56-Skips durch LUN-Szenario ablösen“.
  - Im Punkt Community-Abbilder vermerken, dass das Scrub-Werkzeug vorhanden ist.
- [X] T050 Prüfen, dass unter `src/` nichts geändert wurde (`git diff --stat src/` ist leer, FR-035). Prüfen, dass im Repo keine persönlichen Pfade stehen (`grep -rn "/home/" tools/ test_data/real/ tests/`).
- [X] T051 Alle Prüfabläufe A–H aus quickstart.md durchgehen, danach die vollständige Testsuite `.venv/bin/python -m pytest` ausführen. Ergebnisse im Abschluss melden.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** → **US3 (3)** → **US1 (4)** → **US2 (5)**
- **US4 (6)** hängt nur von Phase 2 ab und `scrub.py`; sie kann nach Phase 3 parallel zu US1 laufen.
- **US5 (7)**: T045/T046 können nach T018 laufen. Die README (T047) schreibt man am besten nach US1, weil sie dann die Erfahrungen aus T030–T032 enthält.
- **Polish (8)** kommt nach allen Stories.

### User Story Dependencies

- **US3** braucht `evaluate` und die Erlaubnisliste (Phase 2).
- **US1** braucht US3 (`scrub_generated`, `verify_entry`, `pack_xz`).
- **US2** braucht eingecheckte Abbilder aus US1 (T030–T032) sowie `evaluate` und `verify_entry`.
- **US4** braucht Phase 2 und T011 (gemeinsames `scrub.py`), aber nicht US1.
- **US5** braucht `Settings` (T018).

### Within Each User Story

Zuerst die Tests (sie müssen fehlschlagen), dann die Umsetzung. Die Läufe mit VICE (T030–T032) kommen erst, wenn alle Module bis T029 fertig sind.

### Parallel Opportunities

- Phase 2: T004/T006/T008 (Tests) und T005/T007/T009 (Module) in verschiedenen Dateien. Die Tests in tests/test_vice_testdata_units.py und tests/test_scrub.py nacheinander schreiben, falls dieselbe Datei betroffen ist.
- US1: T018–T024 betreffen getrennte Module und können parallel laufen. T025 → T026 → T027 → T028 → T029 laufen nacheinander.
- US2: T036–T040 betreffen getrennte Testdateien und können parallel laufen.
- US4 kann parallel zu US1 laufen.

## Parallel Example: User Story 1

```text
T018 config.py   |  T019 scenario.py  |  T020 scenarios/*.toml
T021 screen.py   |  T022 expected.py  |  T023 monitor.py  |  T024 xdisplay.py
→ danach T025 session.py → T026/T027 hdtools.py → T028 build.py → T029 cli.py → T030–T032 Läufe
```

## Implementation Strategy

### MVP

Phase 1, 2 und 3, dann US1 bis T030 (Szenario `leer`). Danach T033–T035 und T039/T040 nur für `leer`. Damit ist der Zirkelschluss „Parser und Tests teilen dasselbe Formatverständnis“ zum ersten Mal mit einem echten, gescrubbten Abbild aufgebrochen.

### Incremental Delivery

1. MVP mit `leer`
2. `alle_typen` und `hinter_dateiende` (T031) plus die übrigen Umstellungen (T036–T038, T041)
3. `volle_tabelle` und Reproduzierbarkeit (T032)
4. Community-Scrub (US4)
5. README und Voraussetzungsprüfung (US5), Polish

## Notes

- Die Läufe mit VICE (T030–T032) sind manuell auf dem Entwicklerrechner auszuführen. Sie gehören nie in pytest/CI.
- Committet wird nur auf ausdrücklichen Wunsch. Gepusht wird nie.
- Die Prototypen in `~/.local/share/cmd-partitionscout/spike-vice/` dienen nur als Vorlage, sie werden nicht kopiert.
