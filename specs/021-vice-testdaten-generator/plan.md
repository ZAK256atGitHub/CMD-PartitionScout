# Implementation Plan: Testdaten-Generator mit VICE

**Branch**: `nicht erstellt` (Arbeit auf `master`) | **Date**: 2026-12-15 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/021-vice-testdaten-generator/spec.md`

## Summary

Ein neues Entwicklerwerkzeug `tools/vice_testdata/` erzeugt echte DHD-Abbilder. Es steuert VICE 3.9 (x64sc mit CMD HD) in einem eigenen Xvfb über den Binary Monitor. Ablauf je Szenario:

1. Mit `create sys` HD-DOS installieren.
2. Den Konfigurationsmodus per XTest-Mausklick aktivieren, abgesichert durch eine Erfolgskontrolle in HD-Tools.
3. Mit HD-Tools die Partitionen anlegen.
4. Die Sollwerte (`LOAD"$=P",8`) als BASIC-Verzeichnisliste direkt aus dem C64-Speicher lesen.

Danach nullt das Werkzeug alles im Systembereich, was nicht auf einer Erlaubnisliste steht (Konfigurationsblock und Sektoren der Partitionstabelle). Es prüft, dass die Auswertung der Anwendung vor und nach dem Scrubben gleich ist. Abgelegt werden `<szenario>.dhd.xz`, `<szenario>.expected.json` und ein Manifest unter `test_data/real/`, byte-reproduzierbar.

Dieselbe Erlaubnisliste nutzt `scrub` für Community-Abbilder. Eine Test-Hilfe entpackt die Abbilder nach `tmp_path`. Neue Tests vergleichen Partitionen, Erkennung und Analyse-Log mit den Sollwerten, und die acht Skips zu `empty_x64sc_.dhd` entfallen. Die Anwendung unter `src/` ändert sich nicht.

## Technical Context

**Language/Version**: Werkzeug Python ≥ 3.11 (`tomllib`). Die Teile, die die Tests nutzen (`scrub`, `evaluate`, `manifest`, `expected`), sowie die Tests selbst laufen mit Python ≥ 3.10.

**Primary Dependencies**: nur die Standardbibliothek (`socket`, `struct`, `subprocess`, `ctypes`, `lzma`, `hashlib`, `json`, `tomllib`, `zlib`, `argparse`). Für die Auswertung nutzt das Werkzeug die Module der Anwendung `cmd_partitionscout.{dhd_analysis, dev_block, disk_set, partition_table, analysis_log, project_file}`, nur lesend. Externe Programme: VICE 3.9 `x64sc`, `Xvfb`, `libX11.so.6`, `libXtst.so.6`.

**Storage**: Dateien:

- im Repo: `test_data/real/*.dhd.xz`, `*.expected.json`, `manifest.json`, Szenarien als TOML
- außerhalb des Repos: Arbeitsordner (Rohabbilder, Diagnose, VICE-Konfiguration) und die Einstellungsdatei

**Testing**: pytest. Neu sind `tests/test_real_images.py` und `tests/test_scrub.py`, außerdem `tests/real_images.py` und `tests/conftest.py`. Fünf bestehende Testmodule werden umgestellt. Die Erzeugung selbst ist nicht Teil der Testsuite (FR-003). Ihre Prüfung erfolgt manuell nach [quickstart.md](quickstart.md). Reine Hilfsfunktionen des Werkzeugs haben eigene Tests ohne VICE: Szenario-Prüfung, Bildschirmcodes, Verzeichnisliste zerlegen, Manifest, Einstellungen.

**Target Platform**: Erzeugen nur unter Linux mit X11-Bibliotheken. Tests auf allen Plattformen der Anwendung.

**Project Type**: Desktop-Anwendung plus Entwickler-CLI (nicht ausgeliefert)

**Performance Goals**: `build --all` dauert höchstens 10 min (SC-001). Das Entpacken in den Tests dauert höchstens 5 s, alle `.xz` zusammen sind höchstens 1 MB groß (SC-005).

**Constraints**:

- Nie Gerät 30 abfragen.
- Für jeden Schritt ein frisches VICE starten.
- Eigener VICE-Konfigurationsordner, ohne `-default`.
- Nur selbst gestartete Prozesse beenden.
- Kein Rohabbild unter `test_data/`.
- Kein HD-DOS-Code im Repo.
- Keine persönlichen Pfade im Repo.

**Scale/Scope**:

- 4 Szenarien
- ca. 14 neue Module im Werkzeug plus README
- 2 neue Testmodule und 2 neue Test-Hilfsdateien, 5 umgestellte Testmodule, 1 neues Testmodul für Hilfsfunktionen des Werkzeugs
- Änderungen an `pyproject.toml` (`pythonpath`), `.gitignore`, `docs/OFFENE_PUNKTE.md` und `CLAUDE.md`

Offene Fragen: keine. Zwei Punkte stehen in [research.md](research.md) als Risiko und werden beim ersten Lauf gemessen: `Window0*` ohne Fenstermanager (R7) und die Laufzeit von „volle Tabelle“ (R13).

## Constitution Check

Die Projektverfassung (`.specify/memory/constitution.md`) enthält nur Platzhalter. Maßgeblich ist CLAUDE.md.

**Vor dem Entwurf: PASS**

- Arbeit lokal auf `master`, kein Push, Commit nur auf Wunsch.
- Das Feature an einem Entwicklerwerkzeug durchläuft Spec Kit komplett.
- Ob das Analyse-Log betroffen ist, wurde geprüft: Die Auswertung ändert sich nicht, das Log wird nur in Tests gelesen (FR-035).

**Nach dem Entwurf: PASS**

- `src/` bleibt unverändert, also müssen die Regeln zum Mitziehen des Analyse-Logs nicht angewendet werden.
- Neu ist eine zweite Stelle, die die Schrittfolge von `MainWindow._show_disk_set` nachbildet: `tools/vice_testdata/evaluate.py`, wie bisher schon `analyse()` in `tests/test_analysis_log.py`. Damit die beiden Stellen nicht auseinanderlaufen, nimmt CLAUDE.md `evaluate.py` in die Liste der Stellen auf, die bei einer Änderung der Auswertung mitzuziehen sind.
- Prozessaufräumen nur über eigene Prozessgruppen, entsprechend der Regel „nur selbst gestartete Programme beenden“.

## Project Structure

### Documentation (this feature)

```text
specs/021-vice-testdaten-generator/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── cli.md
│   ├── files.md
│   └── test-fixture.md
├── checklists/
│   └── requirements.md
└── tasks.md              # /speckit-tasks
```

### Source Code (repository root)

```text
tools/
├── __init__.py                 # NEU, leer
└── vice_testdata/
    ├── __init__.py
    ├── __main__.py             # ruft cli.main()
    ├── README.md               # Voraussetzungen, Einstellungen, Befehle, Formate, Stolpersteine (FR-033)
    ├── cli.py                  # argparse: build, scrub; Exit-Codes (contracts/cli.md)
    ├── config.py               # Settings, Umgebungsvariablen, check_prerequisites (R12)
    ├── scenario.py             # Scenario, load_scenario, ScenarioError (≥3.11, tomllib)
    ├── monitor.py              # Binary-Monitor-Client API 2 (R3)
    ├── screen.py               # Bildschirmcodes → Text, invers-Markierung, wait_for (R4)
    ├── xdisplay.py             # Xvfb starten/aufräumen, Screenshot (PNG), Klick per ctypes (R2, R7)
    ├── session.py              # ViceSession: Start mit eigenem XDG_CONFIG_HOME, type_and_wait, quit (R2, R3)
    ├── hdtools.py              # install_dos, enter_config_mode, create_partition, read_partition_dir, drive_status (R5, R7, R8)
    ├── expected.py             # parse_basic_listing, TYPE_TEXTS, Expected schreiben (R5, R6)   [≥3.10]
    ├── evaluate.py             # evaluate(path) -> Evaluation, Schrittfolge wie MainWindow (R10)  [≥3.10]
    ├── scrub.py                # keep_list, scrub_generated, scrub_community (R9)                [≥3.10]
    ├── manifest.py             # Manifest lesen/schreiben, Vergleich mit Vorfassung (R11)       [≥3.10]
    ├── build.py                # Ablauf je Szenario, Diagnose, atomares Ablegen (R11)
    └── scenarios/
        ├── leer.toml
        ├── alle_typen.toml
        ├── volle_tabelle.toml
        └── hinter_dateiende.toml

test_data/real/                 # NEU, versioniert
├── manifest.json
├── <szenario>.dhd.xz           # je Szenario
└── <szenario>.expected.json

tests/
├── conftest.py                 # NEU: Fixture real_image
├── real_images.py              # NEU: scenario_names, expected, manifest_entry, unpack
├── test_real_images.py         # NEU: FR-029, FR-029a, FR-030, Manifest ↔ Dateien
├── test_scrub.py               # NEU: FR-027a an Kopie von test_data/drive56.dhd
├── test_vice_testdata_units.py # NEU: Szenario-Prüfung, Bildschirmcodes, Listing, Manifest, Einstellungen (ohne VICE)
├── test_main_window.py         # 3 Tests auf Fixture umgestellt (R15)
├── test_disk_set.py            # 2 Tests umgestellt
├── test_partition_table.py     # 1 Test umgestellt
├── test_analysis_log.py        # 1 Test umgestellt
└── test_dev_block.py           # 1 Test umgestellt

pyproject.toml                  # [tool.pytest.ini_options] pythonpath = ["."]
.gitignore                      # Eintrag test_data/empty_x64sc_.dhd entfällt
CLAUDE.md                       # evaluate.py in die Liste „Analyse-Log mitziehen“
docs/OFFENE_PUNKTE.md           # erledigt abhaken, zurückgestellte Punkte + drive56-LUN-Szenario (FR-032, FR-034)
```

**Structure Decision**: Das Werkzeug ist ein eigenes Paket neben `src/`. Setuptools findet nur Pakete unter `src/`, daher wird `tools/` nicht ausgeliefert. Die Module entsprechen dem Vorschlag aus dem Brainstorming. Zusätzlich gibt es `xdisplay.py` (X-Server, Klick, Bildschirmfoto), `evaluate.py` (Auswertung ohne Qt), `expected.py`, `manifest.py`, `scenario.py`, `config.py` und `build.py`, damit jedes Modul eine Aufgabe hat und die Teile ohne VICE testbar sind.

## Umsetzungsreihenfolge (für /speckit-tasks)

1. **Grundlagen ohne VICE**: `config`, `scenario`, `screen` (Umwandlung), `expected.parse_basic_listing`, `manifest`, `evaluate`, `scrub`. Dazu die Hilfstests und `test_scrub.py`. Ergebnis: US4 ist vollständig.
2. **VICE-Ansteuerung**: `xdisplay`, `monitor`, `session`. Erster Durchstich: Szenario `leer` (installieren, auslesen, scrubben, ablegen). Ergebnis: US1 und US3 für ein Szenario.
3. **HD-Tools**: `enter_config_mode` mit Erfolgskontrolle, `create_partition`. Szenarien `alle_typen` und `hinter_dateiende`. Die Tabelle `TYPE_TEXTS` wird anhand von `alle_typen` bestätigt.
4. **`volle_tabelle`** mit Laufzeitmessung (R13), Reproduzierbarkeit mit zweitem Lauf (SC-010).
5. **Tests**: `real_images.py`, `conftest.py`, `test_real_images.py`, die acht Tests umstellen, `.gitignore`.
6. **Dokumentation**: README, CLAUDE.md, OFFENE_PUNKTE.md.

## Complexity Tracking

| Abweichung | Warum nötig | Einfachere Alternative verworfen, weil |
|---|---|---|
| Zweite Nachbildung der Schrittfolge von `_show_disk_set` (`evaluate.py`) | Build und Scrub müssen die Auswertung ohne Qt prüfen (FR-023); die Tests nutzen sie für FR-029a | Ein Import aus `tests/` ins Werkzeug ist verkehrt herum. Eine Verlagerung in `src/` würde die Anwendung ändern, was nicht zum Umfang gehört. Das Risiko, dass die Stellen auseinanderlaufen, ist über die neue Regel in CLAUDE.md abgefangen. |
| X11 über `ctypes` | Konfigurationsmodus nur per Menüklick (Vorversuch) | `xdotool` o. Ä. wäre ein zusätzliches Paket und verstieße gegen die Vorgabe „nur Standardbibliothek“. |
