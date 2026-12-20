# Implementation Plan: Gelöschte Partitionen im Testdaten-Generator

**Branch**: `nicht erstellt` (Arbeit auf `master`) | **Date**: 2026-12-15 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/022-vice-geloeschte-partitionen/spec.md`

## Summary

Der Testdaten-Generator aus Spec 021 lernt, Partitionen mit HD-Tools zu löschen. Szenariodateien beschreiben dafür eine Folge von Schritten (`[[step]]` mit `action = "create" | "delete"`). Das bisherige Format `[[partition]]` bleibt als reine Folge von Anlegeschritten gültig.

Beim Laden spielt das Werkzeug die Schritte auf einer Menge belegter Nummern ab und meldet Fehler, bevor VICE startet. Das neue `hdtools.delete_partition` führt Menüpunkt 5 aus: Es blättert über belegte Nummern, prüft Nummer und Name vor `Y` und wartet auf „PARTITION DELETED.“. `build.py` führt statt offener Partitionen offene Schritte. Der Neustart nach einem Hänger macht dadurch für beide Schrittarten beim selben Schritt weiter.

Die Sollwerte bleiben die Liste `$=P` des C64. Bei Szenarien mit Schritten kommen die Schritte und die gelöschten Nummern mit Namen dazu. Bisherige `expected.json` bleiben byte-gleich.

Ein neues Szenario `geloescht` löscht in der Mitte und am Ende, verwendet eine gelöschte Nummer wieder, legt eine neue Nummer an und lässt zwei Reste übrig. Neue Tests prüfen am eingecheckten Abbild die Reste, die lückenlose Lage ohne Überlappung und das Analyse-Log. Die Anwendung unter `src/` ändert sich nicht.

## Technical Context

**Language/Version**: wie Spec 021. Werkzeug Python ≥ 3.11. `expected.py`, `evaluate.py` und die Tests laufen mit Python ≥ 3.10. `scenario.py` bleibt ohne `tomllib` außerhalb von `load_scenario`.

**Primary Dependencies**: nur die Standardbibliothek. VICE 3.9 `x64sc`, Xvfb, HD-System-Disk mit HD-Tools 1.12 samt Patch `$5043` = `$6F`. Die Module der Anwendung werden nur lesend genutzt.

**Storage**: Dateien:

- neu `tools/vice_testdata/scenarios/geloescht.toml`
- neu `test_data/real/geloescht.dhd.xz` und `geloescht.expected.json`
- ein zusätzlicher Eintrag in `manifest.json`

**Testing**: pytest.

- `tests/test_vice_testdata_units.py`: Schrittformat und Prüfregeln, `_used_steps`, `build_expected` mit und ohne Schritte (bisherige Ausgabe unverändert).
- `tests/test_real_images.py`: Prüfungen für Szenarien mit `deleted` (Reste, Lage, Log-Zählung, SC-005).
- Die Erzeugung selbst läuft wie bisher manuell nach [quickstart.md](quickstart.md).

**Target Platform**: Erzeugen unter Linux mit X11. Tests auf allen Plattformen der Anwendung.

**Project Type**: Entwickler-CLI neben der Desktop-Anwendung, nicht ausgeliefert.

**Performance Goals**: `build geloescht` dauert höchstens 2 min (SC-001), `build --all` höchstens 12 min (SC-002). Die Schätzung steht in research R8 und R9.

**Constraints**: wie Spec 021:

- nie Gerät 30 abfragen; HD-Tools selbst spricht beim Löschen Gerät 30 an, das Werkzeug nicht
- frisches VICE je Abschnitt
- nur selbst gestartete Prozesse beenden
- kein Rohabbild unter `test_data/`

Neu: Die bisherigen vier Szenarien müssen `UNVERÄNDERT` bleiben, auch ihre `expected.json` (research R5).

**Scale/Scope**:

- 1 neues Szenario
- geänderte Module: `scenario.py`, `hdtools.py`, `build.py`, `expected.py`
- README
- 2 Testmodule erweitert
- `docs/OFFENE_PUNKTE.md`

Offene Fragen: keine. Ein Punkt wird beim ersten Lauf bestätigt: das Format der Zeile der Auswahl im Löschdialog (research R2).

## Constitution Check

Die Projektverfassung (`.specify/memory/constitution.md`) enthält nur Platzhalter. Maßgeblich ist CLAUDE.md.

**Vor dem Entwurf: PASS**

- Arbeit lokal auf `master`, kein Push, Commit nur auf ausdrücklichen Wunsch.
- Das Feature an einem Entwicklerwerkzeug durchläuft Spec Kit komplett.
- Ob das Analyse-Log betroffen ist, wurde geprüft. Die Auswertung (`project_file`, `dhd_analysis`, `dev_block`, `disk_set`, `partition_table`, `MainWindow._show_disk_set`) ändert sich nicht. Deshalb müssen weder `analysis_log.py` noch `evaluate.py` oder `analyse()` in `tests/test_analysis_log.py` mitgezogen werden.

**Nach dem Entwurf: PASS**

- `src/` bleibt unverändert. Das Log führt Reste als „leere Einträge … übersprungen“ und zählt sie je Sektor mit (research R6). Die neuen Tests prüfen diese Zählung und dass keine Fehler und keine Hinweise wie „überschneiden sich“ auftauchen. Damit ist FR-012 abgedeckt.
- Stößt ein Test auf einen Fehler der Auswertung, wird er als eigener Bugfix behandelt. Nach CLAUDE.md werden dann Analyse-Log, `GLOSSARY` und `tests/test_analysis_log.py` mitgezogen.
- Neue offene Punkte (z. B. Reste in mehreren Tabellensektoren, Reste in der Anwendung sichtbar machen) kommen nach `docs/OFFENE_PUNKTE.md`.

## Project Structure

### Documentation (this feature)

```text
specs/022-vice-geloeschte-partitionen/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── cli.md
│   └── files.md
├── checklists/
│   └── requirements.md
└── tasks.md              # /speckit-tasks
```

### Source Code (repository root)

```text
tools/vice_testdata/
├── scenario.py        # ScenarioStep, DeletedEntry; [[step]] laden und abspielen; Scenario.steps/deleted/uses_steps;
│                      #   partitions = Endzustand (data-model.md)
├── hdtools.py         # delete_partition, _used_steps, DELETE_TIMEOUT; ggf. eigenes Zeilenmuster für den Löschdialog (R2)
├── build.py           # offene Schritte statt offener Partitionen, used fortschreiben, Ausgabe je Schritt (R3, R4)
├── expected.py        # build_expected: steps/deleted nur bei uses_steps (R5)
├── README.md          # Schrittformat, Szenario geloescht, Ablauf Löschen (FR-014)
└── scenarios/
    └── geloescht.toml # NEU (R8)

test_data/real/
├── geloescht.dhd.xz          # NEU, erzeugt
├── geloescht.expected.json   # NEU, erzeugt
└── manifest.json             # Eintrag geloescht

tests/
├── test_vice_testdata_units.py  # Schrittformat, Prüfregeln, _used_steps, build_expected
└── test_real_images.py          # Reste, Lage, Log-Zählung, SC-005

docs/OFFENE_PUNKTE.md            # Teil „gelöschte Partitionen“ abhaken, Laufzeit festhalten, Folgepunkte
```

**Structure Decision**: Keine neuen Module. Die Erweiterung sitzt in den Modulen, die schon heute für Szenario, HD-Tools, Ablauf und Sollwerte zuständig sind. `evaluate.py`, `scrub.py` und `manifest.py` bleiben unverändert.

## Umsetzungsreihenfolge (für /speckit-tasks)

1. **Probelauf Löschdialog** (R2): einmal von Hand über die bestehenden Bausteine anlegen und löschen und den Bildschirm des Löschdialogs abziehen. Danach steht fest, ob `_ENTRY_ROW` passt.
2. **Grundlagen ohne VICE**: `scenario.py` (Schritte, Prüfung, Endzustand), `expected.py` (Schlüssel `steps`/`deleted`), `hdtools._used_steps`. Dazu die Hilfstests. Ergebnis: FR-001 bis FR-003 und FR-007 prüfbar, bisherige `expected.json` nachweislich gleich.
3. **HD-Tools und Ablauf**: `delete_partition` und `build.py` mit offenen Schritten. Danach `build alle_typen` als Rauchtest (`UNVERÄNDERT`).
4. **Szenario `geloescht`**: Datei anlegen und erzeugen. Laufzeit messen (SC-001), zweiter Lauf `UNVERÄNDERT`.
5. **Tests am Abbild**: Prüfungen in `test_real_images.py`. Falls ein Fehler der Auswertung auftaucht, wird er als eigener Bugfix behandelt (siehe Constitution Check).
6. **Gesamtlauf**: `build --all` zweimal (SC-002, SC-003, FR-013), volle Testsuite.
7. **Dokumentation**: README, `docs/OFFENE_PUNKTE.md`.

## Complexity Tracking

Keine Abweichungen.
