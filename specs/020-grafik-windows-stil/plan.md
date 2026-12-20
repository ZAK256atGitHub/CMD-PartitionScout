# Implementation Plan: Grafikbereich im Stil der Windows-Datenträgerverwaltung

**Branch**: `nicht erstellt` (Arbeit auf `master`) | **Date**: 2026-12-13 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/020-grafik-windows-stil/spec.md`

## Summary

Nur die Darstellung des unteren Bereichs ändert sich. In `disk_view.py` werden die Datenträgerzeilen auf weißem Grund ohne Abstand untereinander gesetzt. Jede Zeile zeichnet unten eine dünne Trennlinie, links liegt ein grau hinterlegtes Infofeld mit einem selbst gezeichneten Laufwerkssymbol (`DriveIconWidget`, kein `QLabel`, damit die Label-Listen der Tests gleich bleiben). Der Grafikbereich setzt eine eigene helle Palette und folgt damit nicht dem Systemdesign. In `partition_bar.py` besteht jeder Block aus einer Leiste (`STRIP_HEIGHT`) und einem Körper. Bei Partitionen hat die Leiste die Typfarbe, der Körper ist weiß, Teilüberlagerungen liegen nur im Körper. Bei Sonderbereichen hat die Leiste Schwarz, Dunkelgrau oder Rot, der Körper behält die heutige Füllung und Schraffur.

Für die Fugen bleibt `layout_segments` unverändert eine lückenlose Aufteilung in Slots, nur mit einer Mindestbreite von 6 + 2 px. Eine neue reine Funktion `block_geometries` macht daraus die gezeichneten Blöcke, indem sie rechts 2 px abzieht, außer beim letzten Block und wenn der Block dadurch unter 6 px fiele. Treffer für Klick und Tooltip, Auswahl, Warnrahmen und Marker beziehen sich auf die gezeichneten Blöcke. Ein Klick auf eine Fuge trifft daher nichts. Die Legende behält ihre Einträge und zeichnet Sonderbereiche mit Leistenstreifen und Schraffur.

## Technical Context

**Language/Version**: Python 3.10 oder neuer

**Primary Dependencies**: PySide6 (QPainter, QPalette); bestehende Module `disk_view`, `partition_bar`, `partition_layout`

**Storage**: keine

**Testing**: pytest (Qt offscreen); `tests/test_partition_bar.py`, `tests/test_partition_layout.py`, `tests/test_disk_view.py`, `tests/test_main_window.py`

**Target Platform**: Linux, Windows, macOS

**Project Type**: Desktop-Anwendung

**Performance Goals**: Neuzeichnen ohne spürbare Verzögerung, wie bisher

**Constraints**: alle bisherigen Funktionen unverändert (FR-010, FR-014, FR-016); Typfarben unverändert (FR-006); immer hell (FR-017); Fugenklick ohne Wirkung (FR-018); Grafik vergrößert das Fenster nicht

**Scale/Scope**: 3 geänderte Quellmodule, 3–4 angepasste Testmodule

## Constitution Check

Die Projektverfassung enthält nur Platzhalter und legt keine verbindlichen Regeln fest.

**Vor dem Entwurf:** PASS. Die UI-Texte bleiben deutsch, es werden keine Dateien geschrieben, gearbeitet wird lokal auf `master` ohne Commit und Push (CLAUDE.md).

**Analyse-Log (CLAUDE.md, Spec 017):** geprüft, nicht betroffen. `project_file.py`, `dhd_analysis.py`, `dev_block.py`, `disk_set.py` und `partition_table.py` sowie die Reihenfolge in `MainWindow._show_disk_set` ändern sich nicht. Die Hinweise (`DiskNote`) erscheinen weiter mit denselben Texten im Infofeld, deshalb bleibt der Abdeckungstest in `tests/test_analysis_log.py` gültig. Es gibt keine neuen Log-Einträge und keine neuen Glossarbegriffe (FR-019). Die Sprungziele (`select_key`, `mark_disk`, `ensure_key_visible`) behalten ihre Schnittstelle.

**Nach dem Entwurf:** PASS. Hinzu kommen eine reine Funktion (`block_geometries`), Farbkonstanten und ein kleines Symbol-Widget. Die bestehende Auswahl- und Layoutlogik wird nicht umgebaut.

## Project Structure

### Documentation (this feature)

```text
specs/020-grafik-windows-stil/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── graphic-style.md
├── checklists/
│   └── requirements.md
└── tasks.md             # /speckit-tasks
```

### Source Code (repository root)

```text
src/cmd_partitionscout/
├── partition_layout.py  # Leisten-/Körperfarben, STRIP_HEIGHT, BLOCK_GAP, block_geometries, Legenden-Leistenfarben
├── partition_bar.py     # Block = Leiste + Körper, gezeichnete Geometrie für Treffer/Marker/Auswahl, Legenden-Kästchen
└── disk_view.py         # weiße Zeilen ohne Abstand, Trennlinie, graues Infofeld, DriveIconWidget, helle Palette

tests/
├── test_partition_layout.py  # neu: block_geometries, Leistenfarben
├── test_partition_bar.py     # Farbprüfungen auf Leiste/Körper, Fugenklick, Legende
├── test_disk_view.py         # Zeilenstil, Symbol, Trennlinie, helle Palette
└── test_main_window.py       # nur falls Geometrieannahmen angepasst werden müssen
```

**Structure Decision**: Einzelprojekt wie bisher. Die Rechen- und Farblogik liegt Qt-frei in `partition_layout.py`, das Zeichnen in `partition_bar.py` und `disk_view.py`.

## Complexity Tracking

Keine Verstöße.
