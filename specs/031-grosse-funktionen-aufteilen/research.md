# Research: Große Funktionen aufteilen

**Feature**: [spec.md](spec.md) · **Datum**: 2026-12-17

## Ausgangslage (gemessen am 17.12.2026)

Komplexität nach ruff C901 (McCabe), alle Funktionen über 15 außerhalb des Petspeed-Decompilers:

| Funktion | Ort | Komplexität |
|---|---|---|
| `build_scenario` | `tools/vice_testdata/build.py:350` | 49 |
| `scenario_from_dict` | `tools/vice_testdata/scenario.py:490` | 28 |
| `_installs` | `tools/vice_testdata/scenario.py:436` | 20 |
| `build_disk_layouts` | `src/cmd_partitionscout/disk_set.py:305` | 19 |
| `assert_view_hints_in_log` | `tests/log_coverage.py:20` | 19 |
| `_step_partition_table` | `src/cmd_partitionscout/analysis_log.py:647` | 17 |

Zweigabdeckung der betroffenen Dateien mit der ganzen Testsuite (`pytest --cov --cov-branch`):

| Datei | Abdeckung | Nicht abgedeckt, soweit in den aufzuteilenden Funktionen |
|---|---|---|
| `disk_set.py` | 99 % | nichts in `build_disk_layouts` (einzig `272->288` in `read_drive_map`) |
| `analysis_log.py` | 99 % | `893-895` (Konfigurationsblock nicht lesbar), `900` (Partitionstabelle nicht gelesen), `657->659` (Lage der Tabelle hinter Dateiende ohne Feld `$5E6`) |
| `build.py` | 91 % | in `build_scenario`: `366` (alter LUN-Ordner), `385` (Klick wiederholt), `413` (Neustarts bei Installationsschritten), `436-437` (VICE-Version weicht ab), `448-453` (Diagnose bei Hänger), `463`, `478`, `496` (Warnungen nach Neustarts), `469->472`, `502` (Reihenfolge der Laufwerke falsch), `506` (falsche LUN-Dateien), `531-532` (Abweichungen als Warnung), `535-538` (`expect_beyond_end`) |
| `scenario.py` | 95 % | in `scenario_from_dict`/`_installs`: `456`, `464`, `499`, `520`, `546`, `574`; in Hilfsfunktionen `381`, `388`, `394` |

## Ausgangslage Testsuite (T001, 17.12.2026)

- `python -m tools.check`: ruff OK, mypy OK, pytest OK mit 1150 bestanden und 1 übersprungen in 35,8 s (gesamt 36,1 s). Vergleichswert für SC-006: höchstens 45,8 s für pytest.
- Komplexität über 10 (ruff C901): `_step_signature` 12, `_step_partition_table` 17, `build_disk_layouts` 19, `partition_placements` 14, `build_disk_segments` 11, `_paint_segment` 15, `segment_tooltip` 13, `read_partition_table` 13, `assert_view_hints_in_log` 19, `decode` 28, `render` 74, `add_drives` 11, `build_scenario` 49, `_store` 14, `_build` 12, `build_expected` 15, `remove_drive` 11, `_drives` 12, `_removals` 12, `_installs` 20, `scenario_from_dict` 28.

## R1 – Warum mutmut im Vorversuch „ohne Test“ meldete

- **Befund**: mutmut 3.10 ordnet Tests den Funktionen über eine „Stats“-Sammlung zu (`mutants/mutmut-stats.json`, Schlüssel `tests_by_mangled_function_name`). Beim ersten Lauf sammelt es für alle Tests (`run_stats_collection(runner)`). Bei jedem späteren Lauf lädt `collect_or_load_stats` die alte Zuordnung und sammelt nur für **neue oder geänderte Tests** nach (`_forget_tests_in_changed_files`, `new_tests()`). Neue Funktionen im Quellcode bei unveränderten Tests bekommen dadurch keinen Test zugeordnet, und ihre Mutanten stehen als „no tests“ da. Im Vorversuch traf das genau die neuen Hilfsfunktionen (`_disk_notes` usw.), weil `mutants/` vom Lauf in Spec 030 noch bestand.
- **Decision**: Das ist eine Eigenheit des Werkzeugs, keine Testlücke. Nach einem Refactoring mit neuen oder umbenannten Funktionen wird der Lauf mit frischer Zuordnung gestartet: Ordner `mutants/` löschen (wie in `docs/MUTATIONSTESTS.md` für den vollständigen Neubeginn schon beschrieben). Zusätzlich gibt `python -m tools.mutation` einen Hinweis aus, wenn Mutanten „ohne Test“ übrig bleiben: „Mutanten ohne Test: Nach neuen oder umbenannten Funktionen ist die Testzuordnung von mutmut veraltet. Ordner mutants/ löschen und neu starten.“ `docs/MUTATIONSTESTS.md` bekommt dazu einen Abschnitt.
- **Bestätigung**: Bei der Umsetzung wird `mutants/` gelöscht und `disk_set.py` neu durchlaufen. Erwartet: 0 „ohne Test“. Das Ergebnis wird hier als Nachtrag festgehalten.
- **Nachtrag R1: Ausgangslauf (T002, 17.12.2026)**: frischer Ordner `mutants/`, unveränderter Code. `disk_set`: 880 getötet, 0 überlebt, 0 ohne Test, 1 Ausnahme, 1 min 35 s.
- **Nachtrag R1: Bestätigung (T004, 17.12.2026)**: nach der Aufteilung (T003) ein Lauf **mit** dem alten Ordner `mutants/`: 703 getötet, 228 ohne Test. Das sind genau alle Mutanten der vier neuen Teilfunktionen (`_disk_notes` 125, `_place_disks` 41, `_display_extent` 32, `_owned_ends` 30). Damit ist die Ursache bestätigt. Danach Lauf mit frischem Ordner: 930 getötet, **1 überlebt**: `_place_disks__mutmut_20` (Blöcke einer fehlenden Datei beim Anordnen 1 statt 0). Vorher tötete ihn die zweite Verwendung derselben Hilfsfunktion für die angezeigte Größe; jetzt ist die Anordnung getrennt. Er ist nicht äquivalent: Steht ein fehlender Datenträger mit dem höchsten Start in einer Tabelle ohne Ende, rückt eine Datei, die nicht in der Tabelle steht, um einen Block nach hinten. Neuer Test `test_unlisted_file_follows_a_missing_last_entry_directly` in `tests/test_disk_set.py`. Danach: **931 getötet, 0 überlebt, 0 ohne Test**, 1 Ausnahme wie in Spec 030. Mehr Mutanten als vorher (931 statt 880), weil die neuen Funktionsköpfe und Aufrufe selbst mutiert werden.
- **Alternatives considered**: nur `mutants/mutmut-stats.json` löschen (würde reichen, ist aber eine Interna des Werkzeugs und kann sich mit einer neuen Version ändern); `tools.mutation` löscht die Zuordnung selbst bei jeder Änderung (zu viel Eingriff in mutmut, jeder Lauf würde langsamer).

## R2 – Zuschnitt von `build_disk_layouts`

- **Decision**: vier Teilschritte als Modul-Funktionen in `disk_set.py`, `build_disk_layouts` ruft sie in der bisherigen Reihenfolge auf (Vorlage: Vorversuch, Komplexität danach höchstens 8):
  - `_place_disks(files, table)` → Startblock je ID/LUN und die Schlüssel aus der Laufwerkstabelle
  - `_owned_ends(starts, table_end)` → Ende des eigenen Bereichs je Datenträger und der letzte Datenträger nach Start
  - `_display_extent(item, start, blocks, end, is_last, partitions)` → angezeigte Blöcke und tolerierte Lücke
  - `_disk_notes(...)` → Hinweise eines Datenträgers in der bisherigen Reihenfolge
- **Rationale**: Jeder Teil entspricht einem Absatz des bisherigen Kommentars und einem Begriff der Spec (Key Entities). Reine Funktionen ohne Zustand, damit die bestehenden Tests sie über `build_disk_layouts` weiter vollständig erreichen.
- **Parameterzahl**: `_disk_notes` bekommt im Vorversuch zehn Parameter. Stattdessen bekommt sie ein kleines, nicht öffentliches Zwischenobjekt `_DiskPlace` (Schlüssel, Datei, Name, Start, Blöcke, Ende, angezeigte Blöcke), das in der Schleife ohnehin entsteht; dazu `table`, `in_map`, `further_signatures`. Siehe [data-model.md](data-model.md).
- **Alternatives considered**: eigene Klasse `_LayoutBuilder` mit Zustand (mehr Umbau, schwerer zu mutieren); Hinweise je Art als eigene Funktion (sechs Funktionen à 5 Zeilen, Reihenfolge der Hinweise wäre über viele Stellen verteilt).

## R3 – Aufteilung von `analysis_log.py`

- **Decision**: `analysis_log.py` wird zum Paket `src/cmd_partitionscout/analysis_log/`. Der Importpfad `cmd_partitionscout.analysis_log` bleibt, `__init__.py` gibt alle bisher von außen genutzten Namen weiter ([contracts/analysis-log-package.md](contracts/analysis-log-package.md)). Module:

  | Modul | Inhalt (bisherige Abschnitte) | ca. Zeilen |
  |---|---|---|
  | `model.py` | Stufen, Sprungziele, `LogTarget`, `LogEntry`, `LogStep`, `AnalysisLog` | 130 |
  | `glossary.py` | `GLOSSARY`, Suchmuster, `explain` | 90 |
  | `drafts.py` | Formatierhilfen, Entwürfe `_Entry`/`_Step`, `finish`, `skipped`, Schritt-Titel | 110 |
  | `steps_open.py` | Schritte 1–4: Datei prüfen, LUN-Dateien suchen, sperren, Signatur | 190 |
  | `steps_config.py` | Schritte 5–6: Konfigurationsblock, Laufwerkstabelle | 130 |
  | `steps_partitions.py` | Schritt 7: Partitionstabelle | 140 |
  | `steps_layout.py` | Schritte 8–10: anordnen, zuordnen, Ergebnis | 130 |
  | `build.py` | `build_open_log`, `build_failed_open_log` | 90 |
  | `export.py` | `log_to_text`, `log_to_markdown` | 90 |

- **`_step_partition_table` (17)**: wird in drei Teile zerlegt: Kopf und Lage der Tabelle, ein Eintrag (`_entry_line`: gelöscht, verworfen, übernommen mit/ohne Hinweis), Abschluss (Abbruch oder Überschneidungen und Ergebnissatz). Erwartete Komplexität danach höchstens 8 je Teil.
- **Rationale**: Die Module folgen den Schritten des Logs und damit den Dateien der Auswertung aus CLAUDE.md („`dev_block.py` → Schritte 5–6“ usw.). Wer die Auswertung ändert, findet das passende Modul am Namen. Ein Paket mit unverändertem Importpfad erspart Änderungen an `main_window.py`, `analysis_log_view.py`, `disk_set_analysis.py`, den Tests und `tools/vice_testdata/evaluate.py`.
- **Mutationstests**: `analysis_log` ist nicht in `[tool.mutmut] only_mutate`; daran ändert sich nichts. Die Paket-Form verträgt sich mit mutmut, falls das Modul später aufgenommen wird (dann Muster `src/cmd_partitionscout/analysis_log/*.py`).
- **Alternatives considered**: Module neben `analysis_log.py` (`analysis_log_steps.py` …) statt Paket (unübersichtlich im Ordner `src/cmd_partitionscout/`); nur `_step_partition_table` aufteilen und die Datei lassen (verfehlt SC-002).

## R4 – Vergleichsdaten für das Analyse-Log (FR-005)

- **Decision**: neuer Test `tests/test_analysis_log_snapshots.py` mit Vergleichsdateien `tests/snapshots/analysis_log-<fall>.json` über den bestehenden Helfer `tests/snapshots.py`. Inhalt je Fall: das Log als JSON (`jsonable(log)`, also alle Schritte, Einträge, Stufen, Werte, Sprungziele und Glossar-Erklärungen), dazu `log_to_text(log)` und `log_to_markdown(log)` als Zeilenlisten. Zeitpunkt fest (`OPENED_AT` wie in `tests/test_analysis_log.py`), Pfade nur mit Dateinamen.
- **Fälle**: alle 18 echten Szenarien aus `test_data/real/` (über die gemeinsame Fixture in `tests/conftest.py`); die abgebrochenen Öffnungen (gesperrt, nicht gefunden, kein Zugriff, LUN-Datei gesperrt) wie in `tests/test_analysis_log.py`; die bisher nicht abgedeckten Wege aus der Tabelle oben (Konfigurationsblock nicht lesbar, Partitionstabelle nicht gelesen, Lage hinter Dateiende) als synthetische Fälle mit `tests/lun_fixtures.py`.
- **Prüfung der Vollständigkeit**: Vor der Aufteilung läuft `pytest tests/test_analysis_log_snapshots.py --cov=cmd_partitionscout.analysis_log --cov-branch`. Ziel: 100 % Zeilen und Zweige des Moduls nur durch die Vergleichsfälle; jede Lücke bekommt einen weiteren Fall.
- **Rationale**: Die Vergleichsdateien halten den gesamten sichtbaren Inhalt fest, nicht nur einzelne Sätze wie die bestehenden Tests. Eine Abweichung zeigt sich als Diff (Spec 030, research R7).
- **Laufzeit**: die echten Abbilder werden schon von anderen Tests entpackt (Fixture mit Sitzungs-Cache); erwartet unter 2 s zusätzlich.
- **Nachtrag R4 (T008–T013, 17.12.2026)**: Umgesetzt mit drei Abweichungen vom Entwurf:
  1. **Kompakte Form statt `jsonable(log)`**: Mit vollem JSON samt Text und Markdown waren die Vergleichsdateien 6,8 MB groß. Jetzt steht je Schritt und Eintrag eine Zeile mit allen Feldern (Nummer, Stufe, Text, Werte, Sprungziel, Erklärungen), dazu die berechneten Zähler (`entry_count`, `hint_count`, `error_count`, `expanded_initially`). Ein Test prüft, dass die kompakte Form jedes Feld der Datenklassen enthält, damit ein neues Feld nicht unbemerkt fehlt.
  2. **Text und Markdown** werden nur für die abgebrochenen Öffnungen, die synthetischen Fälle und drei echte Szenarien (`klein`, `hinter_dateiende`, `luns_grenze`) festgehalten. Sie folgen aus dem Log, und diese Fälle decken die Exportfunktionen vollständig ab.
  3. **Katalog aus Spec 025**: Die echten Szenarien und die geplanten synthetischen Fälle erreichten nur 90 % der Zweige. Die 55 beschädigten Abbilder aus `tests/mutations.py` werden in `test_mutations.py::test_mutation` schon ausgewertet; dort kam der Vergleich mit einer Vergleichsdatei dazu (ohne Text und Markdown), ohne zweite Auswertung. Dazu vier weitere synthetische Fälle (erneut geöffnet, zwei weitere Signaturen, Konfigurationsblock ohne `$5E1`/`$5E2`/`$5E6`). Drei Wege sind über eine echte Datei nicht erreichbar und rufen `build_open_log` direkt auf (begründet im Test).
  
  Ergebnis: 90 Vergleichsdateien `tests/snapshots/analysis_log-*.json`, zusammen 1,9 MB, **100 % Zeilen und Zweige** von `analysis_log.py` allein durch die Vergleichsfälle. Pfade enthalten den Platzhalter `<ordner>`. Die 11 Tests zu den Teilprüfungen der Abdeckungsregel (R10) schlagen jeweils an. `python -m tools.check`: 1200 Tests in 37,2 s (+1,4 s gegenüber T001).
- **Alternatives considered**: Vergleich alter und neuer Fassung im selben Testlauf (alte Fassung müsste als Kopie im Repo bleiben); nur Markdown festhalten (Sprungziele stehen nicht im Text).

## R5 – Absicherung des Generators (FR-006)

- **Decision**: Die bestehende Testhilfe `Pipeline` in `tests/test_vice_testdata_build.py` (Attrappen für `ViceSession`, HD-Tools-Funktionen und X-Server) wird um eine Aufzeichnung erweitert: Reihenfolge der Aufrufe (`calls`, `drive_calls`), geöffnete Sitzungen (Abbild, `system_disk`, `quit`), alle Ausgabezeilen mit auf `<t>` normierter Dauer, Warnungen und Ergebnis (`BuildResult`). Neuer Test `tests/test_vice_testdata_build_snapshots.py` legt das für **jedes** der 18 Szenarien als Vergleichsdatei `tests/snapshots/build-<szenario>.json` ab.
- **Fehlerwege**: Die ungetesteten Zweige aus der Tabelle oben bekommen gezielte Tests über `Pipeline.failures` und Szenario-Änderungen (`replace(scenario, …)`): Hänger in „add drive“ und beim Entfernen mit Diagnoseordner, Neustarts bei HD-Tools, abweichende VICE-Version, falsche Reihenfolge der Laufwerke, fehlende LUN-Datei, `expect_beyond_end` erfüllt und verletzt, vorhandener alter LUN-Ordner, wiederholter Klick. Ziel: 100 % Zweige in `build_scenario` mit der Testsuite, gemessen wie oben.
- **Regel aus FR-006**: Diese Tests und Vergleichsdateien entstehen **vor** dem Aufteilen und werden danach nicht geändert (Ausnahme: Importe).
- **`scenario_from_dict`/`_installs`**: Für jede Fehlermeldung in beiden Funktionen gibt es einen parametrisierten Fall in `tests/test_vice_testdata_units.py` mit exaktem Wortlaut und Feld (`ScenarioError(source, field, text)`). Fehlende Fälle laut Abdeckung: `456`, `464`, `499`, `520`, `546`, `574` sowie `381`, `388`, `394`. Dazu ein Test, dass alle 18 Szenario-Dateien zu denselben `Scenario`-Objekten führen (Vergleichsdatei `tests/snapshots/scenarios.json`). **Reihenfolge der Prüfungen**: Hat eine Datei mehrere Fehler, entscheidet die Reihenfolge, welcher gemeldet wird. Ein Test mit einer Datei mit zwei Fehlern pro Paar benachbarter Prüfungen wäre zu viel; stattdessen bleibt die Reihenfolge der Prüfungen beim Aufteilen erhalten (Code-Review), und die Vergleichsfälle decken jede Meldung einzeln ab.
- **Alternatives considered**: nur der Lauf mit echtem VICE (lange Laufzeit, prüft Fehlerwege nicht); neue eigene Attrappe statt `Pipeline` (doppelte Pflege).
- **Nachtrag R5 (T022–T027, 17.12.2026)**:
  - Alle 18 Szenarien laufen mit der Attrappe durch und enden mit `UNVERÄNDERT`; keines musste ausgelassen werden. Dafür bekam die Attrappe zusätzlich `delete_partition` (Szenarien mit Löschschritten).
  - `viele_luns` allein braucht 25 s (54 Laufwerke). Entscheidung: läuft immer mit, deshalb SC-006 auf höchstens 35 s mehr angehoben.
  - Gezielte Tests für die Zweige von `build_scenario` (T024): danach sind alle Zeilen und Zweige von `build_scenario` abgedeckt. In `build.py` bleiben nur Lücken außerhalb der Zielfunktion (139, 155→159, 293–296, 640).
  - `scenario.py` (T025): Meldungen von `scenario_from_dict`, `_installs` und `_partitions_and_steps` mit exaktem Wortlaut, dazu kaputte TOML-Datei. Übrig: 92, 115, 202 (Eigenschaften außerhalb der Zielfunktionen) und **574**. Zeile 574 („clear_below = false braucht einen Startblock über 0“) ist nicht erreichbar: Der Startblock der zweiten Installation muss schon vorher über dem der ersten liegen, ist also nie 0. Die Prüfung bleibt beim Aufteilen in T029 unverändert stehen (verhaltensneutral, Entscheidung über Entfernen gehört nicht zu diesem Refactoring).
  - `tests/snapshots/scenarios.json` (T026): 100 KB.
  - Zwischenmessung (T027): `python -m tools.check` grün, 1248 Tests in 64,1 s (Ausgang 35,8 s, also +28,3 s; SC-006 erfüllt). Stand von `tests/` als Bezug für SC-007 gesichert.

## R6 – Zuschnitt des Generators

- **Decision `build_scenario`**: Die verschachtelten Funktionen teilen Zustand (`session`, `warnings`, `drive_table`, `version`). Er wandert in eine nicht öffentliche Klasse `_ScenarioBuild` in `build.py` mit je einer Methode pro Abschnitt des Ablaufs aus dem Modul-Docstring: `prepare_files`, `vice`, `install_all` (mit `install`, `compose`), `add_drives_part`, `run_partition_steps`, `remove_and_check_drives`, `read_drive`, `check_partitions`, `scrub_and_store`. `build_scenario` behält Signatur und Rückgabe, legt das Objekt an und behält den `try/except`-Rahmen mit Diagnose und `session.quit()` unverändert. Ziel: jede Methode höchstens 10.
- **Wichtig**: `session` zeigt wie bisher auf die zuletzt gestartete Sitzung und wird nach dem Lesen des Laufwerksstatus auf `None` gesetzt; im Fehlerfall wird genau diese Sitzung beendet. Die Vergleichsdateien aus R5 halten das fest (Sitzungen mit `quit`).
- **Decision `scenario_from_dict`**: Teilprüfungen als Funktionen in Reihenfolge der heutigen Prüfungen: `_check_name_and_keys`, `_image_sizes`, `_hints_and_beyond`, `_top_level_steps` (Schritte bzw. Partitionen, `delete_fails`), `_drives_before`, `_visible_after_installs`. Die doppelte Prüfung der Partitionsliste wird nicht zusammengelegt, wenn sich dadurch Feldnamen oder Reihenfolge der Meldungen ändern würden.
- **Decision `_installs`**: Prüfung einer einzelnen Installation als `_install(raw, index, …)` herauslösen, dazu `_install_options` für `clear_below`/`expect_error`.
- **Alternatives considered**: `build_scenario` als Folge freier Funktionen mit vielen Parametern (Zustand müsste durchgereicht werden); Szenario-Prüfung mit einem Schema-Werkzeug (neue Abhängigkeit, Meldungen würden sich ändern).
- **Nachtrag R6 (T028–T031, 17.12.2026)**:
  - `_installs` 20 → 8, mit `_install` 6 und `_install_options` 8.
  - `scenario_from_dict` 28 → 5, Teilprüfungen höchstens 7 (`_top_level_steps`).
  - Die Partitionsliste oben wird jetzt doch über `_partitions_and_steps` gelesen. Feldnamen (`partition`, `partition[i]`, `partition[i].number`) und Meldungen sind gleich. Die Prüfungen von `delete_fails` stehen weiter vor dem Lesen der Schritte, also bleibt die Reihenfolge der Meldungen gleich.
  - `build_scenario` 49 → 4. In `_ScenarioBuild` hat keine Methode eine Komplexität über 6. Abweichend vom Entwurf gibt es zusätzlich die Methoden `add_drives_before_steps`, `remove_drives_part`, `hang_saver`, `open_hdtools_on`, `open_config`, `report_clicks` und `warn_restarts`. `warn_restarts` fasst die vier gleich gebauten Warnungen „<n> VICE-Neustart(s) wegen hängendem …“ zusammen.
  - Wie vorher bleibt `prepare_files` außerhalb des `try`: Ein Fehler beim Anlegen der Arbeitsdateien bricht ab und ergibt kein `FEHLER`-Ergebnis.
  - `git diff` gegen den Stand von `tests/` nach T027: keine Änderung.

## R7 – Lauf mit echtem VICE (FR-008)

- **Decision**: `python -m tools.vice_testdata build --all` nach Abschluss aller Änderungen am Generator. Der Generator vergleicht schon heute jedes neu gebaute Abbild samt Erwartungswerten und LUN-Dateien mit `test_data/real/` und meldet je Szenario `UNVERÄNDERT`, sonst `OK` mit Warnung „Abweichung zur Vorfassung“ (`_store`). Bei gleichem Abbild bleibt auch das Erstellungsdatum im Manifest erhalten. Erwartung: alle 18 Szenarien `UNVERÄNDERT`, `git status` danach ohne Änderung unter `test_data/`.
- **Laufzeit**: zuletzt 23 min 4 s für 18 Szenarien (16.12.2026, Hyper-V).
- **Bei Abweichung**: `git diff`/`git restore test_data/real` und Ursache untersuchen; erst wenn sie nicht vom Refactoring kommt, ist das Feature davon nicht betroffen (Spec, Edge Cases). Ergebnis als Nachtrag hier.
- **Alternatives considered**: Bau in einen getrennten Ordner und Vergleich der Prüfsummen (doppelt zu dem, was `_store` schon tut).
- **Nachtrag R7 (T033, 17.12.2026)**: `build --all` nach Abschluss aller Änderungen am Generator, 23 min 23 s.
  - 17 Szenarien `UNVERÄNDERT`.
  - `start_max` brach beim Lesen des Laufwerksstatus ab: `ValueError: not enough values to unpack (expected 4, got 2)` in `hdtools.drive_status`.
  - Ursache: kein Fehler durch das Refactoring, sondern ein Wettlauf, den es schon vorher gab. `drive_status` nimmt die Zeile mit `ST=` vom ersten Bildschirm, auf dem sie erscheint, also möglicherweise bevor `PRINT` sie fertig geschrieben hat. Diese Funktion wurde nicht geändert. Aufgerufen wird sie wie vorher genau einmal, nach dem Lesen des Laufwerks.
  - `build start_max` allein lief danach gleich durch: `UNVERÄNDERT`.
  - `git status test_data` zeigt danach keine Änderung. Der Wettlauf steht als eigener Punkt in docs/OFFENE_PUNKTE.md.

## R8 – ruff-Regel C901 (FR-009)

- **Decision**: In `pyproject.toml` `select` um `"C90"` ergänzen, `[tool.ruff.lint.mccabe] max-complexity = 15`, und in `per-file-ignores` für `"tools/petspeed_decompiler/*"` zusätzlich `"C901"` mit Kommentar „wird beim eigenen Repo aufgeteilt (docs/OFFENE_PUNKTE.md)“. Die Regel wird **zuletzt** eingeschaltet, wenn alle übrigen Funktionen darunter liegen, damit `python -m tools.check` zwischendurch grün bleibt.
- **Test**: `tests/test_check.py` bekommt einen Test, der ruff mit der Projektkonfiguration auf zwei erzeugte Dateien in einem Temp-Ordner anwendet: eine Funktion mit Komplexität 16 wird gemeldet, eine mit 15 nicht. So fällt auf, wenn jemand die Regel oder die Grenze entfernt.
- **Alternatives considered**: `# noqa: C901` an den beiden Decompiler-Funktionen (gleichwertig, aber die Ausnahme stünde nicht an zentraler Stelle); Grenze nur für `src/` (die Spec verlangt `tools/` und `tests/`).
- **Nachtrag R8 (T034–T036, 17.12.2026)**: Umgesetzt wie geplant. Der Test in `tests/test_check.py` gibt den erzeugten Code nicht als Datei im Temp-Ordner an ruff, sondern über die Standardeingabe mit `--stdin-filename`. So gelten die Pfadregeln der Projektkonfiguration, und auch die Ausnahme unter `tools/petspeed_decompiler/` lässt sich prüfen. Vor der Regel schlug der Test fehl, danach ist er grün. Außer `render` und `decode` liegt keine Funktion über 15.

## R9 – Analyse-Log und CLAUDE.md (FR-011)

- **Decision**: Inhalt des Logs und `GLOSSARY` bleiben unverändert, geprüft durch R4. Angepasst werden nur Verweise: CLAUDE.md („Das Log wird in `src/cmd_partitionscout/analysis_log.py` … aufgebaut“) nennt danach das Paket `src/cmd_partitionscout/analysis_log/` und die Zuordnung Auswertungsdatei → Schritt-Modul. Specs älterer Features bleiben unverändert (historisch).
- **Nachtrag R9 (T039, 17.12.2026)**: Das `GLOSSARY` gleicht Wort für Wort dem des alten Moduls `analysis_log.py` im letzten Commit (16 Begriffe). Alle 90 Vergleichsdateien `tests/snapshots/analysis_log-*.json` sind byteweise gleich dem Stand nach T013. Der Abdeckungstest ist grün. Das Analyse-Log hat sich durch das Feature also nicht geändert.

## R10 – `assert_view_hints_in_log` (FR-013)

- **Decision**: Die Testhilfe in `tests/log_coverage.py` prüft fünf Regeln nacheinander (Hinweise der Datenträger, nicht gespeicherte Bereiche, Zeilen der Laufwerkstabelle, Partitionen ohne passende Daten samt Überschneidungen, gelöschte Partitionen). Jede Regel wird eine eigene Funktion `_assert_disk_notes`, `_assert_unstored`, `_assert_drive_rows`, `_assert_partition_hints`, …; `assert_view_hints_in_log` ruft sie in derselben Reihenfolge auf. Signatur und Meldungen der Assertions bleiben gleich.
- **Absicherung**: Der Abdeckungstest läuft wie bisher über alle echten Szenarien und den Katalog aus Spec 025 (`tests/test_mutations.py`). Zusätzlich wird geprüft, dass jede Teilprüfung bei einem absichtlich verfälschten Log anschlägt (ein Fall je Regel), damit beim Aufteilen keine Regel stillschweigend wegfällt.
