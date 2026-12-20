# Implementation Plan: Altes System unter neuem System im Testdaten-Generator

**Branch**: `nicht erstellt` (Arbeit auf `master`) | **Date**: 2026-12-16 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/026-vice-altes-system/spec.md`

## Summary

Der Vorversuch ist abgeschlossen (research.md R1–R4):

- HD-DOS bootet von zwei Systemen das untere, genau wie die Anwendung. Der befürchtete Fehler besteht also nicht.
- `create sys` mit `N` erzeugt kein brauchbares zweites System, sondern bricht mit `WRITE ERROR 4` ab.

Laut Klärung entstehen deshalb drei Szenarien:

- `altes_system`: Das Werkzeug setzt es aus zwei vollständigen Installationen zusammen (`install_mode = "compose"`). Die Sollwerte kommen weiter per `$=P` vom fertigen Abbild.
- `neuinstallation_abgebrochen`: der echte Ablauf `create sys` im Installationsmodus mit `N` und erwartetem `WRITE ERROR 4` (`install_mode = "reinstall"`).
- `start_max`: Startblock 32640, nur eine Szenariodatei.

In der Anwendung läuft die Signatursuche künftig bis zum Dateiende weiter (gewählt wird weiter die erste Signatur). Jede weitere Signatur erscheint als Hinweis am Datenträger 0 (`DiskNote` „weitere Signatur“) und im Analyse-Log. Das Scrubben erhält die Strukturen aller Systeme und nullt bis zum Ende des obersten.

## Technical Context

**Language/Version**: wie Spec 021–024. Anwendung Python ≥ 3.10 mit PySide6. Werkzeug Python ≥ 3.11 (`tomllib`). `scenario.py` (außer `load_scenario`), `expected.py`, `manifest.py`, `evaluate.py` und die Tests laufen mit Python ≥ 3.10.

**Primary Dependencies**: Werkzeug nur Standardbibliothek. VICE 3.9 `x64sc`, Xvfb, HD-System-Disk mit `create sys` v1.12 und `rewrite dos` v1.10, HD-Tools 1.12 (Patch `$5043` = `$6F`).

**Storage**: Dateien:

- neu `tools/vice_testdata/scenarios/{altes_system,neuinstallation_abgebrochen,start_max}.toml`
- neu unter `test_data/real/`: je Szenario `<name>.dhd.xz` und `<name>.expected.json`, drei neue Einträge in `manifest.json`
- Einstellungsdatei: neuer optionaler Klickpunkt `[click] install_item`

**Testing**: pytest.

- `tests/test_dhd_analysis.py`: Suche bis zum Dateiende, `further_x_blocks`, neue Form von `signature_candidates`.
- `tests/test_disk_set.py`: `DiskNote` „weitere Signatur“ nur an ID 0/LUN 0.
- `tests/test_analysis_log.py`: Einträge im Schritt „CMD-HD-Signatur suchen“ (Treffer, weitere Signatur als Hinweis, Zusammenfassung dahinter), Glossar, `analyse()` mitgezogen, Abdeckungstest mit den neuen Abbildern.
- `tests/test_vice_testdata_units.py`: Prüfregeln für `[[install]]`, `install_dos` mit `clear_below`/`expect_error` (Ersatz-Session), Zusammensetzen mit Lageprüfung, `keep_list`/Scrubben mit mehreren Systemen und ohne gültige Systempartition, `build_expected` mit Installationen.
- `tests/test_real_images.py`: X, Partitionen wie `$=P`, Hinweise und Log für die drei neuen Abbilder.
- Erzeugen manuell nach [quickstart.md](quickstart.md).

**Target Platform**: Erzeugen unter Linux mit X11; Anwendung und Tests auf allen Zielplattformen.

**Project Type**: Desktop-Anwendung (`src/`) plus Entwickler-CLI (`tools/vice_testdata/`, nicht ausgeliefert).

**Performance Goals**:

- Testsuite höchstens 10 s langsamer (SC-005)
- eingecheckte Dateien höchstens 1 MiB je Szenario (SC-004)
- Signatursuche bis zum Dateiende: Öffnen von `gross` (256 MiB, 4096 Lesezugriffe) höchstens 0,1 s langsamer als vorher

**Constraints**: wie Spec 021–024:

- frisches VICE je Abschnitt
- nur selbst gestartete Prozesse beenden
- kein Rohabbild unter `test_data/`
- bisherige 14 Szenarien `UNVERÄNDERT`, samt Manifesteintrag und `expected.json`

Wichtig: Die neue Signatursuche ändert das Analyse-Log jedes Abbilds (Zusammenfassung hinter dem Treffer). `expected.json` und Manifest enthalten keine Log-Texte, die geänderte Auswertung muss beim Scrubben aber vor und nach gleich sein. Die Mutationstests (Spec 025) dürfen keinen neuen Fund ohne Erklärung bekommen.

**Scale/Scope**:

- Anwendung: `dhd_analysis.py`, `disk_set.py`, `analysis_log.py` (Signaturschritt, Glossar), `main_window.py` (Parameter durchreichen)
- Werkzeug: `scenario.py`, `config.py`, `hdtools.py`, `build.py`, `expected.py`, `evaluate.py`, `scrub.py`, README
- Tests: 6 Module, 3 neue Szenarien
- `docs/OFFENE_PUNKTE.md`

## Constitution Check

Die Projektverfassung (`.specify/memory/constitution.md`) enthält nur Platzhalter. Maßgeblich ist CLAUDE.md.

**Vor dem Entwurf: PASS**

- Spec-Kit-Durchlauf für ein Feature am Testdaten-Generator: eingehalten (specify → Vorversuch → Klärung → plan).
- Arbeit auf `master`, kein Push, Commit nur auf Wunsch: eingehalten.
- Analyse-Log: Es ist betroffen und ausdrücklich eingeplant, mit Signaturschritt, `DiskNote` im Schritt „Datenträger anordnen“, `GLOSSARY` sowie den Nachbildungen `tools/vice_testdata/evaluate.py` und `analyse()` in `tests/test_analysis_log.py`. Der Abdeckungstest gilt auch für den neuen Hinweis.
- Offene Punkte: Zwei Punkte werden abgehakt, und Befunde aus R1–R3 werden eingetragen.

**Nach dem Entwurf: PASS**. Der Hinweis läuft über den vorhandenen `DiskNote`-Weg, deshalb braucht es keine neue Abdeckungsregel. `MainWindow._show_disk_set` und beide Nachbildungen bekommen dieselbe Änderung (Parameter `further_signatures`).

## Project Structure

### Documentation (this feature)

```text
specs/026-vice-altes-system/
├── plan.md              # diese Datei
├── research.md          # Vorversuch R1–R5, Entscheidungen D1–D8
├── data-model.md        # Installationen, Suchergebnis, Hinweis, Scrubben
├── quickstart.md        # Prüfschritte
├── contracts/
│   ├── files.md         # Szenarioformat, Einstellungen, Ablage, Sollwerte
│   └── app.md           # Signatursuche, DiskNote, Analyse-Log
└── tasks.md             # /speckit-tasks
```

### Source Code (repository root)

```text
src/cmd_partitionscout/
├── dhd_analysis.py      # Suche bis Dateiende, further_x_blocks, signature_candidates(file_size)
├── disk_set.py          # build_disk_layouts(..., further_signatures=()), DiskNote "further_signature"
├── analysis_log.py      # Schritt 4: weitere Signaturen, Zusammenfassung; GLOSSARY
└── main_window.py       # further_signatures an build_disk_layouts

tools/vice_testdata/
├── scenario.py          # [[install]], install_mode, ScenarioInstall, Prüfregeln
├── config.py            # [click] install_item
├── hdtools.py           # click_install_mode; install_dos(clear_below, expect_error)
├── build.py             # compose / reinstall, Lageprüfung, Sollwerte vom fertigen Abbild
├── expected.py          # scenario_values.installs, install_mode
├── evaluate.py          # further_x_blocks in Evaluation, Parameter an build_disk_layouts
├── scrub.py             # Strukturen aller Systeme behalten, Ende des obersten Systems
├── README.md
└── scenarios/{altes_system,neuinstallation_abgebrochen,start_max}.toml

tests/
├── test_dhd_analysis.py, test_disk_set.py, test_analysis_log.py
├── test_vice_testdata_units.py, test_real_images.py
└── (test_mutations.py nur, falls Befunde sich ändern)
```

**Structure Decision**: bestehende Struktur, keine neuen Module.

## Reihenfolge

1. Klärung zu D7: Verhalten von `drive_status`/`read_partition_dir` auf dem abgebrochenen Abbild aus dem Vorversuch.
2. Anwendung: Suche, `DiskNote`, Log, Glossar, Nachbildungen, Tests mit synthetischen Abbildern (zwei Signaturen). Dann prüfen, dass die bisherigen Abbilder unberührt bleiben: Ein Test wertet alle eingecheckten Abbilder aus und erwartet `further_x_blocks == ()`, also gleiche Bereiche beim Scrubben. Zusätzlich liefern `build leer` und `build geloescht` stichprobenhaft `UNVERÄNDERT` (kein `--all`, weil `viele_luns` allein ca. 1 h braucht).
3. Werkzeug: Schema, Installationsmodus, `install_dos`, `compose`, `reinstall`, Scrubben, Sollwerte.
4. Szenarien bauen, Tests mit echten Abbildern, README, `docs/OFFENE_PUNKTE.md`.

## Complexity Tracking

Keine Verstöße gegen CLAUDE.md, daher leer.
