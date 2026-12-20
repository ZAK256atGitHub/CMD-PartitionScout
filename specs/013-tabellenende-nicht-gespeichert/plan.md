# Implementation Plan: Ende der Laufwerkstabelle und „Nicht gespeichert“-Bereiche

**Branch**: `nicht erstellt` (Arbeit auf `master`) | **Date**: 2026-12-12 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/013-tabellenende-nicht-gespeichert/spec.md`

## Summary

`read_drive_map` liefert künftig ein `DriveMap` mit den Einträgen bis zur ersten `$FF`-Endmarke und deren Startadresse als Tabellenende (bzw. „keine Endmarke“). `build_disk_layouts` nutzt das Ende als Bereichsgrenze des letzten Eintrags und als frühesten Start angehängter Dateien, kennzeichnet den Datenträger mit dem höchsten Start (`is_last`) und erkennt 1-Block-Lücken (`gap_tolerated`). `build_disk_segments` teilt jede Zeile in Zonen (frei/Partition, Überlappt, **Nicht gespeichert**, Nicht vorhanden), überlagert Partitionsteile grau bzw. rot und verkürzt große „Nicht gespeichert“-Bereiche auf 25 % über ein Anzeigegewicht. `layout_segments`, Balken, Legende und `main_window` übernehmen Gewicht, neue Schraffur und verkürzte Zeilenlänge.

## Technical Context

**Language/Version**: Python 3.10 oder neuer

**Primary Dependencies**: PySide6; bestehende Module `disk_set`, `partition_layout`, `partition_bar`, `main_window`

**Storage**: Keine; Dateien werden nur gelesen

**Testing**: pytest (Qt offscreen, wie bisher); synthetische Sets über `tests/lun_fixtures.py` (wird um ein explizites Tabellenende erweitert); `test_data/drive56/` optional

**Target Platform**: Linux, Windows, macOS

**Project Type**: Desktop-Anwendung

**Performance Goals**: unverändert ≤ 2 s für 56 Dateien (SC-006); die Verkürzung ist O(Abschnitte)

**Constraints**: Rein lesend; Begriff „Laufwerkstabelle“; keine Erwähnung der 55-Geräte-Grenze; Regeln aus 010/012 (Mindestbreite, Auswahl, Scrollen) bleiben

**Scale/Scope**: 4 Quellmodule, 4 Testmodule plus Fixture

## Constitution Check

Die Projektverfassung enthält nur Platzhalter und legt keine verbindlichen Regeln fest.

**Vor dem Entwurf:** PASS – keine Dateiänderungen, deutsche UI-Texte, lokale Arbeit auf `master` ohne Commit/Push (CLAUDE.md).

**Nach dem Entwurf:** PASS – die gesamte Logik bleibt Qt-frei in `disk_set.py`/`partition_layout.py` und ist ohne GUI testbar.

## Project Structure

### Documentation (this feature)

```text
specs/013-tabellenende-nicht-gespeichert/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── disk-set.md
├── checklists/
│   └── requirements.md
└── tasks.md
```

### Source Code (repository root)

```text
src/cmd_partitionscout/
├── disk_set.py           # DriveMap, Endmarke, is_last, gap_tolerated, Zonen, Verkürzung
├── partition_layout.py   # UNSTORED_KIND, Gewicht, Beschriftung, Tooltip, Legende
├── partition_bar.py      # graue Schraffur und Überlagerung, Legende nach Bezeichnung
└── main_window.py        # Abschnitte immer aufbauen, verkürzte Zeilenlänge

tests/
├── lun_fixtures.py       # build_dhd(..., table_end=...)
├── test_disk_set.py
├── test_partition_layout.py
├── test_partition_bar.py
└── test_main_window.py
```

**Structure Decision**: Bestehende Einzelprojektstruktur; keine neuen Module.

## Complexity Tracking

Keine Verstöße.
