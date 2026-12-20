# Implementation Plan: Mehrere SCSI-Laufwerke (IDs/LUNs) im Testdaten-Generator

**Branch**: `nicht erstellt` (Arbeit auf `master`) | **Date**: 2026-12-16 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/024-vice-mehrere-luns/spec.md`

## Summary

Die zentrale Frage aus der Spec ist weitgehend geklärt (research R1): Auf der HD-System-Disk liegt „add drive“ v2.00. Es trägt im Konfigurationsmodus das erste neue SCSI-Laufwerk, das es beim Durchsuchen in ID/LUN-Reihenfolge findet, hinten in die Laufwerkstabelle ein. Eine gemischte Reihenfolge entsteht, indem je Durchgang nur die LUN-Datei des nächsten Laufwerks neben die DHD-Datei gelegt wird (R2).

Ein Vorversuch bestätigt zuerst, dass das in VICE funktioniert und dass HD-Tools Partitionen auf weitere Laufwerke und über Laufwerksgrenzen legt (R1–R3). Fällt er negativ aus, greift die Rückfallregel der Spec.

Szenarien bekommen `[[drive]]` (ID, LUN, Größe, `in_table`). `build.py` trägt die Laufwerke nacheinander mit „add drive“ ein und liest danach die Tabelle vom Bildschirm als Sollwert `c64.drives` (R5). Manifest, Ablage und Test-Fixture lernen Sätze aus mehreren Dateien: LUN-Dateien werden vollständig genullt und einzeln komprimiert, beim Entpacken stromweise und sparse geschrieben, sitzungsweit nur einmal (R6).

Drei neue Szenarien:

- `luns_grenze`: zwei weitere Laufwerke in gemischter Reihenfolge, zwei Partitionen über Laufwerksgrenzen (research.md, Nachtrag R4)
- `luns_loeschen`: dasselbe mit Löschen vor Partitionen auf anderen Laufwerken (Löschfehler)
- `viele_luns`: Nachbau von `drive56` mit 55 Laufwerken in gemischter Reihenfolge plus `.s67` außerhalb der Tabelle

Die drei `drive56`-Skips werden auf `viele_luns` umgestellt, ein neuer Test gleicht `tests/lun_fixtures.py` mit `luns_grenze` ab. `src/` ändert sich voraussichtlich nicht.

## Technical Context

**Language/Version**: wie Spec 021–023. Werkzeug Python ≥ 3.11. `scenario.py` (außer `load_scenario`), `expected.py`, `manifest.py`, `evaluate.py` und die Tests laufen mit Python ≥ 3.10.

**Primary Dependencies**: nur die Standardbibliothek. VICE 3.9 `x64sc`, Xvfb, HD-System-Disk mit `create sys` v1.12, HD-Tools 1.12 (Patch `$5043` = `$6F`) und „add drive“ v2.00.

**Storage**: Dateien:

- neu `tools/vice_testdata/scenarios/{luns_grenze,luns_loeschen,viele_luns}.toml`
- neu unter `test_data/real/`: je Szenario `<name>.dhd.xz`, `<name>.s<ID><LUN>.xz` je LUN-Datei, `<name>.expected.json`
- `manifest.json` mit drei neuen Einträgen samt `lun_files`

**Testing**: pytest.

- `tests/test_vice_testdata_units.py`: Prüfregeln für `[[drive]]`, Lesen der Tabelle von „add drive“ (Bildschirmtext), Ablauf von `add_drive` mit Ersatz-Session, Manifest mit `lun_files` (Rundreise, bisherige Einträge byte-gleich), `build_expected` mit Laufwerken.
- `tests/test_real_images.py`: Laufwerke wie `c64.drives`, Startblöcke nach Tabellenreihenfolge, Aufteilung über die Grenze, Hinweise, Log; Vergleich mit `lun_fixtures`.
- `tests/test_dev_block.py`, `tests/test_disk_set.py`, `tests/test_main_window.py`: `drive56`-Skips auf `real_image("viele_luns")`.
- Erzeugen manuell nach [quickstart.md](quickstart.md).

**Target Platform**: Erzeugen unter Linux mit X11. Tests auf allen Plattformen der Anwendung.

**Project Type**: Entwickler-CLI neben der Desktop-Anwendung, nicht ausgeliefert.

**Performance Goals**:

- Testsuite höchstens 30 s langsamer, höchstens 500 MB Platz für entpackte Abbilder (SC-006, R6)
- eingecheckte Dateien höchstens 2 MiB je Szenario (SC-005)
- Ansicht von `viele_luns` in unter 2 s (wie bisher bei `drive56`)
- Erzeugen ohne festes Zeitziel, geschätzt 12–15 min für `viele_luns` (R11)

**Constraints**: wie Spec 021–023:

- frisches VICE je Abschnitt
- nur selbst gestartete Prozesse beenden
- kein Rohabbild unter `test_data/`
- bisherige zehn Szenarien `UNVERÄNDERT`, samt Manifesteintrag und `expected.json`

Neu:

- Gerät 30 wird nur von den Programmen der System-Disk angesprochen, nicht vom Werkzeug.
- Rohdaten bis ca. 1,6 GB im Arbeitsordner, LUN-Dateien sparse angelegt.

**Scale/Scope**:

- 3 neue Szenarien
- geänderte Module: `scenario.py`, `hdtools.py` (`add_drive`, Tabelle lesen), `build.py`, `expected.py`, `manifest.py`
- `tests/real_images.py`, `tests/conftest.py`
- 5 Testmodule
- README, `docs/OFFENE_PUNKTE.md`

Offene Fragen: Die Annahmen aus research R1–R3 bestätigt der Vorversuch: Gerät 30, Adresse des „hardware block“, Sichtbarkeit nachgelegter LUN-Dateien, Partitionen über Laufwerksgrenzen. Von ihm hängt der weitere Umfang ab.

## Constitution Check

Die Projektverfassung (`.specify/memory/constitution.md`) enthält nur Platzhalter. Maßgeblich ist CLAUDE.md.

**Vor dem Entwurf: PASS**

- Arbeit lokal auf `master`, kein Push, Commit nur auf ausdrücklichen Wunsch.
- Das Feature an einem Entwicklerwerkzeug durchläuft Spec Kit komplett.
- Ob das Analyse-Log betroffen ist, wurde geprüft (R10). Die Auswertung behandelt LUN-Dateien, Tabellenreihenfolge und Aufteilung seit Spec 012/015 allgemein. Geplant ist keine Änderung an `analysis_log.py`, `GLOSSARY`, `evaluate.py` oder `analyse()` in `tests/test_analysis_log.py`.

**Nach dem Entwurf: PASS**

- `src/` bleibt voraussichtlich unverändert. Neue Tests prüfen die Log-Einträge zu den Laufwerken und zur Aufteilung (FR-016).
- Das größte Risiko für einen Fehler der Auswertung ist `luns_loeschen`. Er würde als eigener Bugfix behandelt, mit Analyse-Log, `GLOSSARY`, `evaluate.py` und `analyse()` nach CLAUDE.md.
- Folgepunkte für `docs/OFFENE_PUNKTE.md`: „Laufwerk entfernen“ mit „add drive“ (R8), Sortierung der Laufwerke in der Anzeige (schon eingetragen).

## Project Structure

### Documentation (this feature)

```text
specs/024-vice-mehrere-luns/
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
├── scenario.py        # ScenarioDrive, Scenario.drives, Prüfregeln (data-model.md)
├── hdtools.py         # add_drive, parse_drive_table (Bildschirm von „add drive“)
├── build.py           # LUN-Dateien anlegen und nachlegen, Durchgänge add_drive, Scrubben aller Dateien
├── expected.py        # c64.drives, scenario_values.drives, Abweichungen der Reihenfolge
├── manifest.py        # LunFileEntry, ManifestEntry.lun_files, verify_entry für alle Dateien
├── README.md          # [[drive]], Ablauf „add drive“, Szenarien, Beobachtungen zum Löschfehler
└── scenarios/
    ├── luns_grenze.toml    # NEU
    ├── luns_loeschen.toml  # NEU
    └── viele_luns.toml     # NEU (gemischte Reihenfolge, fest in der Datei)

tests/
├── real_images.py               # unpack: alle Dateien, stromweise, sparse
├── conftest.py                  # real_image sitzungsweit
├── test_vice_testdata_units.py
├── test_real_images.py
├── test_dev_block.py            # drive56-Skip → viele_luns
├── test_disk_set.py             # drive56-Skip → viele_luns
└── test_main_window.py          # drive56-Skip → viele_luns

docs/OFFENE_PUNKTE.md
```

**Structure Decision**: Keine neuen Module. „add drive“ wird in `hdtools.py` bedient, weil dort schon alle Programme der System-Disk liegen. `scrub.py` bleibt unverändert, `evaluate.py` auch.

## Umsetzungsreihenfolge (für /speckit-tasks)

1. **Vorversuch** (quickstart.md A, FR-001): „add drive“ in VICE, Reihenfolge über nachgelegte Dateien, Partition über die Grenze, Löschen. Ergebnis in research.md und `docs/OFFENE_PUNKTE.md`. Danach entscheiden: voller Umfang, Teilmenge oder nur Dokumentation (FR-002).
2. **Grundlagen ohne VICE**: `scenario.py` (`[[drive]]`), `manifest.py` (`lun_files`), `expected.py` (`drives`), `tests/real_images.py` und `conftest.py` (mehrere Dateien, stromweise, sitzungsweit). Bisherige Manifesteinträge und `expected.json` nachweislich gleich.
3. **„add drive“ und Ablauf**: `hdtools.add_drive`, Tabelle lesen, `build.py`. Rauchtest `build leer` (`UNVERÄNDERT`).
4. **`luns_grenze`** erzeugen, Tests für Laufwerke, Grenze, Log, Fixture-Abgleich.
5. **`luns_loeschen`** erzeugen, Beobachtungen festhalten, Tests.
6. **`viele_luns`** erzeugen, `drive56`-Tests umstellen, Laufzeit und Platz der Testsuite messen.
7. **Gesamtprüfung**: `build geloescht` (`UNVERÄNDERT`), volle Testsuite ohne Skips.
8. **Dokumentation**: README, `docs/OFFENE_PUNKTE.md`.

## Complexity Tracking

| Abweichung | Warum nötig | Einfachere Alternative verworfen, weil |
|------------|-------------|----------------------------------------|
| Neue Bedienung eines Programms der System-Disk („add drive“) | Ohne es entsteht keine Laufwerkstabelle mit mehreren Laufwerken (R1) | HD-Tools 1.12 hat keinen Menüpunkt dafür; die Tabelle selbst zu schreiben würde unser eigenes Formatverständnis testen statt HD-DOS |
| Sitzungsweites Entpacken in `conftest.py` | `viele_luns` (1,6 GB) je Test zu entpacken gefährdet SC-006 (R6) | Entpacken je Test kostet geschätzt 3–6 s pro Test |
