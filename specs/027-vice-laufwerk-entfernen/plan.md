# Implementation Plan: Laufwerk entfernen im Testdaten-Generator

**Branch**: `nicht erstellt` (Arbeit auf `master`) | **Date**: 2026-12-16 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/027-vice-laufwerk-entfernen/spec.md`

## Summary

Der Vorversuch ist abgeschlossen (research.md R1–R3):

- „add drive“ v2.00 entfernt jedes Zusatzlaufwerk, das man per Cursor auswählt, nur das Systemlaufwerk nicht. Die folgenden Laufwerke rücken nach, ihre Startblöcke sinken um die Größe des entfernten Laufwerks. Geändert werden nur Bytes der Laufwerkstabelle, die Partitionstabelle bleibt byte-gleich.
- HD-DOS listet danach alle Partitionen unverändert, egal ob die Datei des entfernten Laufwerks noch neben der DHD-Datei liegt.
- Die Anwendung zeigt die Datei des entfernten Laufwerks als „nicht in Laufwerkstabelle“. Partitionen, die jetzt auf anderen Daten oder auf dem ausgetragenen Laufwerk liegen, bekommen keinen Hinweis. Das ist ein Befund für den offenen Punkt B2, keine Änderung in diesem Feature.

Laut Klärung entsteht ein Szenario `luns_entfernt`: Aufbau wie `luns_grenze`, danach wird ID 1/LUN 0 entfernt, die Datei `.s10` wird mit eingecheckt. Das Werkzeug bekommt dafür `[[remove_drive]]`, die Funktion `remove_drive` in `hdtools.py` und einen Leser der Laufwerkstabelle, der die Cursor-Markierung übergeht. Die Anwendung bleibt unverändert. Neue Tests prüfen das echte Abbild mit und ohne `.s10`.

## Technical Context

**Language/Version**: wie Spec 021–026. Anwendung Python ≥ 3.10 mit PySide6. Werkzeug Python ≥ 3.11 (`tomllib`). `scenario.py` (außer `load_scenario`), `expected.py`, `manifest.py`, `evaluate.py` und die Tests laufen mit Python ≥ 3.10.

**Primary Dependencies**: Werkzeug nur Standardbibliothek. VICE 3.9 `x64sc`, Xvfb, HD-System-Disk mit „add drive“ v2.00, HD-Tools 1.12 mit Patch.

**Storage**: Dateien:

- neu `tools/vice_testdata/scenarios/luns_entfernt.toml`
- neu unter `test_data/real/`: `luns_entfernt.dhd.xz`, `luns_entfernt.s10.xz`, `luns_entfernt.s01.xz`, `luns_entfernt.expected.json`, ein neuer Eintrag in `manifest.json`
- keine neuen Einstellungen

**Testing**: pytest.

- `tests/test_vice_testdata_units.py`: Prüfregeln für `[[remove_drive]]`, erwartete Tabelle nach dem Entfernen, `parse_drive_table` mit Cursor-Markierung, `remove_drive` mit Ersatz-Session (Anzahl CRSR runter, `N` bei falscher Rückfrage), `build_expected` mit `removed_drives`, bisherige Szenarien ohne neue Schlüssel.
- `tests/test_real_images.py`: `luns_entfernt` mit Laufwerken, Startblöcken, Partitionen wie `$=P`, erwartetem Hinweis; Variante ohne `.s10` mit den Hinweisen „reicht über das Ende“.
- `tests/test_analysis_log.py`: Abdeckungstest und Log-Einträge zu Laufwerken für `luns_entfernt` mit und ohne `.s10`.
- Erzeugen manuell nach [quickstart.md](quickstart.md).

**Target Platform**: Erzeugen unter Linux mit X11; Anwendung und Tests auf allen Zielplattformen.

**Project Type**: Desktop-Anwendung (`src/`, hier unverändert) plus Entwickler-CLI (`tools/vice_testdata/`, nicht ausgeliefert).

**Performance Goals**: Bau von `luns_entfernt` ca. 1 min; Testsuite höchstens 5 s langsamer (SC-006); eingecheckte Dateien zusammen höchstens 1 MiB (SC-005).

**Constraints**: wie Spec 021–026:

- frisches VICE je Durchgang
- nur selbst gestartete Prozesse beenden
- kein Rohabbild unter `test_data/`
- bisherige 17 Szenarien `UNVERÄNDERT`, samt Manifesteintrag und `expected.json`
- Stichprobe für die Rückwärtsverträglichkeit: `build luns_grenze` meldet `UNVERÄNDERT` (SC-003). Kein `--all`, weil `viele_luns` allein 15–23 min braucht.

**Scale/Scope**:

- Werkzeug: `scenario.py`, `hdtools.py`, `build.py`, `expected.py`, README
- Tests: 3 Module, 1 neues Szenario
- `docs/OFFENE_PUNKTE.md`

## Constitution Check

Die Projektverfassung (`.specify/memory/constitution.md`) enthält nur Platzhalter. Maßgeblich ist CLAUDE.md.

**Vor dem Entwurf: PASS**

- Spec-Kit-Durchlauf für ein Feature am Testdaten-Generator: eingehalten (specify → Vorversuch → Klärung → plan).
- Arbeit auf `master`, kein Push, Commit nur auf Wunsch: eingehalten.
- Analyse-Log: geprüft. Die Auswertung ändert sich nicht, also bleiben `analysis_log.py`, `GLOSSARY`, `evaluate.py` und `analyse()` unverändert. Das neue Abbild läuft durch den Abdeckungstest, neue Tests prüfen die Log-Einträge zu den Laufwerken (FR-011). Ein Absturz oder falscher Wert wäre ein eigener Bugfix mit Log-Anpassung (FR-012).
- Offene Punkte: „Laufwerk entfernen“ wird abgehakt, B2 bekommt den Befund aus R3 und das neue Abbild als Testgrundlage.

**Nach dem Entwurf: PASS**. Der Entwurf berührt `src/` nicht. Die Änderung an `parse_drive_table` betrifft nur das Werkzeug und ändert keine bisherigen Sollwerte, weil die Cursor-Markierung beim Eintragen nicht vorkommt.

## Project Structure

### Documentation (this feature)

```text
specs/027-vice-laufwerk-entfernen/
├── plan.md              # diese Datei
├── research.md          # Vorversuch R1–R4, Entscheidungen D1–D5
├── data-model.md        # Szenario, Entfernen, erwartete Tabelle, Sollwerte
├── quickstart.md        # Prüfschritte
├── contracts/
│   └── files.md         # Szenarioformat, Ablauf, Ablage, Sollwerte
└── tasks.md             # /speckit-tasks
```

### Source Code (repository root)

```text
tools/vice_testdata/
├── scenario.py          # [[remove_drive]], ScenarioRemoval, Prüfregeln, final_drive_order
├── hdtools.py           # remove_drive; parse_drive_table übergeht die Cursor-Markierung
├── build.py             # remove_drives nach Laufwerken und Schritten, Neustart bei Hängern
├── expected.py          # expected_drive_order ohne entfernte Laufwerke, scenario_values.removed_drives
├── README.md
└── scenarios/luns_entfernt.toml

tests/
├── test_vice_testdata_units.py
├── test_real_images.py
└── test_analysis_log.py
```

**Structure Decision**: bestehende Struktur, keine neuen Module.

## Reihenfolge

1. Werkzeug ohne VICE: Schema und Prüfregeln, erwartete Tabelle, `parse_drive_table`, `build_expected`, Unit-Tests. Danach prüfen, dass alle bisherigen Szenarien unverändert laden und ihre Sollwerte ohne neue Schlüssel entstehen.
2. Werkzeug mit VICE: `remove_drive`, Einbindung in `build.py` mit Neustart bei Hängern.
3. `build luns_entfernt` zweimal (zweiter Lauf `UNVERÄNDERT`) und `build luns_grenze` (`UNVERÄNDERT`).
4. Tests mit dem echten Abbild (mit und ohne `.s10`), Analyse-Log, README, `docs/OFFENE_PUNKTE.md`.

## Complexity Tracking

Keine Verstöße gegen CLAUDE.md, daher leer.
