# Implementation Plan: Ziehbarer Trenner zwischen oberem und unterem Bereich

**Branch**: `nicht erstellt` (Arbeit auf `master`) | **Date**: 2026-12-13 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/019-bereiche-trenner/spec.md`

## Summary

Das feste `QVBoxLayout` des Hauptfensters (Reiter oben, Datenträgeransicht und Legende unten, Höhengrenze 320 px, Streckfaktoren aus Spec 017) wird durch einen vertikalen `QSplitter` ersetzt. Oben liegt `top_tabs`, unten ein neuer Container `bottom_area` mit `disk_view` und `partition_legend`. Die feste Höchstgrenze und `_update_top_area_height` entfallen. Stattdessen führt `MainWindow` für zwei Reitergruppen („Tabellen“ = Partitionen/DevBlock, „Analyse“) je eine Aufteilung. Sie bleibt `None` (Standard), bis der Benutzer den Trenner in dieser Gruppe zieht. Danach wird für „Tabellen“ die Höhe des oberen Bereichs in Pixeln gemerkt, für „Analyse“ sein Anteil an der Gesamthöhe. Eine reine Funktion in einem neuen Modul `area_split.py` rechnet aus Gruppe, Gesamthöhe, gemerktem Wert und Mindesthöhen die Splitter-Größen aus. Sie wird beim ersten Anzeigen und bei jedem Wechsel der Reitergruppe angewendet. Bei Fenster-Größenänderungen sorgen die Streckfaktoren des Splitters (Tabellen 0 : 1, Analyse 3 : 2) für das bisherige Verhalten. Nichts wird über einen Neustart hinaus gespeichert.

## Technical Context

**Language/Version**: Python 3.10 oder neuer

**Primary Dependencies**: PySide6 6.12 (`QSplitter`); bestehende Module `main_window`, `disk_view`, `partition_bar`

**Storage**: Keine (Aufteilung nur im Speicher, FR-008)

**Testing**: pytest (Qt offscreen); `tests/test_main_window.py`, `tests/test_partition_table_view.py`, neu `tests/test_area_split.py`

**Target Platform**: Linux, Windows, macOS

**Project Type**: Desktop-Anwendung

**Performance Goals**: Ziehen ohne spürbare Verzögerung (Splitter-Standardverhalten, `opaqueResize` an)

**Constraints**: Startaufteilung wie heute (FR-007: Tabellen oben 320 px, Analyse 3 : 2); kein Zuklappen (FR-004); keine Einstellungsdatei; kein Tastenkürzel

**Scale/Scope**: 1 neues kleines Modul, 1 geändertes Quellmodul, 3 Testmodule

## Constitution Check

Die Projektverfassung enthält nur Platzhalter und legt keine verbindlichen Regeln fest.

**Vor dem Entwurf:** PASS. Die UI-Texte bleiben deutsch, es werden keine Dateien geschrieben, gearbeitet wird lokal auf `master` ohne Commit und Push (CLAUDE.md).

**Analyse-Log (CLAUDE.md, Spec 017):** geprüft, nicht betroffen. Weder `project_file.py`, `dhd_analysis.py`, `dev_block.py`, `disk_set.py`, `partition_table.py` noch die Reihenfolge in `MainWindow._show_disk_set` ändern sich. Es geht nur um die Anordnung der Ansichten. Es gibt keinen neuen Log-Eintrag, keinen Glossarbegriff und keine Änderung an `tests/test_analysis_log.py` (FR-010). Die Sprünge aus dem Log (`_on_log_target`) wechseln weiter den Reiter, die Aufteilung folgt dann über `currentChanged`.

**Nach dem Entwurf:** PASS. Ein kleines, rein rechnendes Modul kommt hinzu, `_update_top_area_height` und `TOP_AREA_MAX_HEIGHT` als Grenze fallen weg. Damit ist die Lösung insgesamt nicht komplexer als vorher.

## Project Structure

### Documentation (this feature)

```text
specs/019-bereiche-trenner/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── area-splitter.md
├── checklists/
│   └── requirements.md
└── tasks.md             # /speckit-tasks
```

### Source Code (repository root)

```text
src/cmd_partitionscout/
├── area_split.py        # neu: Reitergruppen, Standardwerte, Größenberechnung (rein, ohne Qt-Widgets)
└── main_window.py       # QSplitter statt QVBoxLayout, bottom_area, Aufteilung je Gruppe

tests/
├── test_area_split.py           # neu: Berechnung der Größen, Mindesthöhen, Standardwerte
├── test_main_window.py          # Spec-014/017-Tests auf Splitter umstellen, neue Trenner-Tests
└── test_partition_table_view.py # Anordnungstest: Splitter statt Layout
```

**Structure Decision**: Einzelprojekt wie bisher. Die Rechenlogik kommt in ein eigenes Modul, damit sie ohne Fenster getestet werden kann. Die Verdrahtung bleibt in `main_window.py`.
