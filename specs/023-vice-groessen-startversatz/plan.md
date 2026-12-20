# Implementation Plan: Plattengrößen, Startversatz und Reste in Folgesektoren im Testdaten-Generator

**Branch**: `nicht erstellt` (Arbeit auf `master`) | **Date**: 2026-12-16 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/023-vice-groessen-startversatz/spec.md`

## Summary

Der Testdaten-Generator bekommt einen optionalen Schlüssel `start_block` für Szenarien. Beim Installieren stellt das Werkzeug ihn in `create sys` mit `+`/`-` ein (research R1). Zulässig sind Vielfache von 128 von 0 bis 32640, mit mindestens 2048 freien Blöcken dahinter. Bei 0 entfällt die Frage „clear area below system?“. Ohne den Schlüssel läuft die Installation genau wie bisher.

Fünf neue Szenarien entstehen allein aus den vorhandenen Bausteinen:

- `klein` (2 MiB) und `gross` (256 MiB, eine Partition beginnt hinter 32 MiB) für die Plattengrößen
- `start_null` (X = 0) und `start_hoch` (X = 4096) für den Startversatz
- `folgesektoren` mit Resten in den Sektoren 1 und 2 der Partitionstabelle

Scrub, Manifest und Evaluate rechnen schon mit X und brauchen keine Änderung (R4). Die Sollwerte bekommen `scenario_values.start_block` nur bei gesetztem Schlüssel. Bisherige `expected.json` bleiben byte-gleich.

Neue Tests prüfen Größe, X und Reste je Sektor an den eingecheckten Abbildern. Die Anwendung unter `src/` ändert sich nicht.

## Technical Context

**Language/Version**: wie Spec 021/022. Werkzeug Python ≥ 3.11. `scenario.py` (außer `load_scenario`), `expected.py`, `evaluate.py` und die Tests laufen mit Python ≥ 3.10.

**Primary Dependencies**: nur die Standardbibliothek. VICE 3.9 `x64sc`, Xvfb, HD-System-Disk mit `create sys` v1.12 und HD-Tools 1.12 samt Patch `$5043` = `$6F`.

**Storage**: Dateien:

- neu `tools/vice_testdata/scenarios/{klein,gross,start_null,start_hoch,folgesektoren}.toml`
- neu `test_data/real/<name>.dhd.xz` und `<name>.expected.json` für alle fünf
- fünf zusätzliche Einträge in `manifest.json`

**Testing**: pytest.

- `tests/test_vice_testdata_units.py`: Prüfregeln für `start_block`, `disk_blocks`, `build_expected` mit und ohne `start_block` (bisherige Ausgabe unverändert), Tastenfolge der Installation (ohne VICE, über eine Attrappe der Sitzung).
- `tests/test_real_images.py`: Plattengröße (Laufwerkstabelle, Ende des verfügbaren Bereichs, Start > 32 MiB bei `gross`), X aus den Sollwerten, Reste in Folgesektoren.
- Die Erzeugung selbst läuft wie bisher manuell nach [quickstart.md](quickstart.md).

**Target Platform**: Erzeugen unter Linux mit X11. Tests auf allen Plattformen der Anwendung.

**Project Type**: Entwickler-CLI neben der Desktop-Anwendung, nicht ausgeliefert.

**Performance Goals**: Testsuite höchstens 30 s langsamer (SC-004, R7). Jede eingecheckte Datei höchstens 1 MiB (SC-005). Für `build --all` gibt es kein Zeitziel, die Schätzung steht in R9.

**Constraints**: wie Spec 021/022:

- nie Gerät 30 abfragen
- frisches VICE je Abschnitt
- nur selbst gestartete Prozesse beenden
- kein Rohabbild unter `test_data/`
- HD-Tools wird nicht anders bedient (FR-013)
- die bisherigen fünf Szenarien bleiben `UNVERÄNDERT`, samt `expected.json`

Neu: Das rohe 256-MiB-Abbild entsteht nur im Arbeitsordner des Werkzeugs.

**Scale/Scope**:

- 5 neue Szenarien
- geänderte Module: `scenario.py`, `hdtools.py` (`install_dos`), `build.py` (Startblock weiterreichen, Fortschrittszeile), `expected.py`
- README
- 2 Testmodule erweitert
- `docs/OFFENE_PUNKTE.md`

Offene Fragen: keine. Beim ersten Lauf werden bestätigt: Dauer des Größenfelds bei `gross` (R3), Größe von `gross.dhd.xz` (R7) und die Laufzeit der Testsuite (R7).

## Constitution Check

Die Projektverfassung (`.specify/memory/constitution.md`) enthält nur Platzhalter. Maßgeblich ist CLAUDE.md.

**Vor dem Entwurf: PASS**

- Arbeit lokal auf `master`, kein Push, Commit nur auf ausdrücklichen Wunsch.
- Das Feature an einem Entwicklerwerkzeug durchläuft Spec Kit komplett.
- Ob das Analyse-Log betroffen ist, wurde geprüft (R8). Die Auswertung (`project_file`, `dhd_analysis`, `dev_block`, `disk_set`, `partition_table`, `MainWindow._show_disk_set`) ändert sich nicht. Deshalb müssen weder `analysis_log.py` noch `GLOSSARY`, `evaluate.py` oder `analyse()` in `tests/test_analysis_log.py` mitgezogen werden.

**Nach dem Entwurf: PASS**

- `src/` bleibt unverändert. Die neuen Abbilder laufen durch die vorhandenen Log-Tests (keine Fehler, nur erwartete Hinweise). Neue Tests prüfen das X im Log-Eintrag der Signatur und die Zählung der leeren Einträge in den Folgesektoren. Damit ist FR-016 abgedeckt.
- Stößt ein Test auf einen Fehler der Auswertung, z. B. bei X = 0 oder bei Partitionen hinter 32 MiB, wird er als eigener Bugfix behandelt. Nach CLAUDE.md werden dann Analyse-Log, `GLOSSARY` und `tests/test_analysis_log.py` mitgezogen.
- Folgepunkte kommen nach `docs/OFFENE_PUNKTE.md`, z. B. Startblock an der Obergrenze 32640 oder ein Abbild mit alter Signatur unterhalb eines neu installierten Systems („clear area“ mit `N`).

## Project Structure

### Documentation (this feature)

```text
specs/023-vice-groessen-startversatz/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── files.md
├── checklists/
│   └── requirements.md
└── tasks.md              # /speckit-tasks
```

### Source Code (repository root)

```text
tools/vice_testdata/
├── scenario.py        # Scenario.start_block, install_start_block, disk_blocks; Prüfregeln (data-model.md)
├── hdtools.py         # install_dos(session, start_block=384): +/- bis zum Wert, clear area nur bei ≠ 0 (R1)
├── build.py           # Startblock an install_dos weiterreichen; Installationszeile nennt ihn
├── expected.py        # scenario_values.start_block nur bei gesetztem Schlüssel (R4)
├── README.md          # start_block, zulässige Plattengrößen, neue Szenarien (FR-017)
└── scenarios/
    ├── klein.toml          # NEU (R2)
    ├── gross.toml          # NEU (R2, R3)
    ├── start_null.toml     # NEU (R5)
    ├── start_hoch.toml     # NEU (R5)
    └── folgesektoren.toml  # NEU (R6)

test_data/real/
├── {klein,gross,start_null,start_hoch,folgesektoren}.dhd.xz          # NEU, erzeugt
├── {klein,gross,start_null,start_hoch,folgesektoren}.expected.json   # NEU, erzeugt
└── manifest.json                                                     # fünf Einträge

tests/
├── test_vice_testdata_units.py  # start_block-Prüfung, disk_blocks, build_expected, Tastenfolge install_dos
└── test_real_images.py          # Größe, X, Reste in Folgesektoren

docs/OFFENE_PUNKTE.md            # Plattengrößen, Startversatz, Folgesektoren abhaken; Folgepunkte
```

**Structure Decision**: Keine neuen Module. `evaluate.py`, `scrub.py`, `manifest.py` und `tests/real_images.py` bleiben unverändert. `conftest.py` bekommt ein sitzungsweites Entpacken nur, wenn die Messung nach R7 es verlangt.

## Umsetzungsreihenfolge (für /speckit-tasks)

1. **Laufzeit der Testsuite messen** (R7), bevor sich etwas ändert.
2. **Grundlagen ohne VICE**: `scenario.py` (`start_block`, Prüfregeln, `disk_blocks`), `expected.py` (`start_block`). Dazu die Hilfstests. Ergebnis: FR-005/FR-006 prüfbar, bisherige `expected.json` nachweislich gleich.
3. **Installation**: `install_dos` mit Startblock und `build.py`. Danach `build leer` als Rauchtest (`UNVERÄNDERT`).
4. **Startversatz**: `start_null` und `start_hoch` anlegen und erzeugen, zweiter Lauf `UNVERÄNDERT`. Tests für X.
5. **Plattengrößen**: `klein` und `gross` anlegen und erzeugen. Dauer des Größenfelds und Dateigröße festhalten (R3, R7). Tests für Größe und Start > 32 MiB.
6. **Folgesektoren**: `folgesektoren` anlegen und erzeugen. Test für Reste in mindestens zwei Folgesektoren.
7. **Gesamtprüfung**: `build alle_typen` und `build geloescht` (`UNVERÄNDERT`), volle Testsuite, Laufzeit mit Schritt 1 vergleichen (SC-004). Falls nötig, sitzungsweites Entpacken in `conftest.py`.
8. **Dokumentation**: README, `docs/OFFENE_PUNKTE.md`.

## Complexity Tracking

Keine Abweichungen.
