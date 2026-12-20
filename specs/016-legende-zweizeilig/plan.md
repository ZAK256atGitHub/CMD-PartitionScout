# Implementation Plan: Zweizeilige Legende mit Tooltips

**Branch**: `nicht erstellt` (Arbeit auf `master`) | **Date**: 2026-12-12 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/016-legende-zweizeilig/spec.md`

## Summary

`partition_layout.py` bekommt die Qt-freie Aufteilung der Legende in zwei Zeilen (`LEGEND_ROWS`: Partitionstypen / besondere Bereiche), die Beschreibungen aus FR-005 (`LEGEND_DESCRIPTIONS`) und `legend_tooltip(label)`, das Bezeichnung und umbrochene Beschreibung zusammensetzt. `LEGEND_ENTRIES` bleibt als Verkettung beider Zeilen erhalten. `PartitionLegendWidget` zeichnet zwei Zeilen, berechnet die Rechtecke der Einträge (`entry_rects`, `entry_at`) und zeigt beim `QEvent.ToolTip` den passenden Tooltip; dafür entfällt `WA_TransparentForMouseEvents`, Klicks bleiben wirkungslos und der Fokus bleibt `NoFocus`.

## Technical Context

**Language/Version**: Python 3.10 oder neuer

**Primary Dependencies**: PySide6; bestehende Module `partition_layout`, `partition_bar`

**Storage**: Keine

**Testing**: pytest (Qt offscreen); `tests/test_partition_layout.py`, `tests/test_partition_bar.py`, `tests/test_main_window.py`

**Target Platform**: Linux, Windows, macOS

**Project Type**: Desktop-Anwendung

**Performance Goals**: Zeichnen und Trefferprüfung der 13 Einträge vernachlässigbar

**Constraints**: Legende erzwingt keine Mindestbreite (`minimumSizeHint().width() == 0`), genau 2 Zeilen hoch, keine Fokusannahme; Farben/Schraffuren unverändert

**Scale/Scope**: 2 Quellmodule, 2–3 Testmodule

## Constitution Check

Die Projektverfassung enthält nur Platzhalter und legt keine verbindlichen Regeln fest.

**Vor dem Entwurf:** PASS – deutsche UI-Texte, keine Dateiänderungen, lokale Arbeit auf `master` ohne Commit/Push (CLAUDE.md).

**Nach dem Entwurf:** PASS – Texte und Zeilenaufteilung Qt-frei in `partition_layout.py` und ohne GUI testbar; keine neuen Module.

## Project Structure

### Documentation (this feature)

```text
specs/016-legende-zweizeilig/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── legend.md
├── checklists/
│   └── requirements.md
└── tasks.md
```

### Source Code (repository root)

```text
src/cmd_partitionscout/
├── partition_layout.py   # LEGEND_ROWS, LEGEND_DESCRIPTIONS, legend_tooltip(); LEGEND_ENTRIES = Zeile 1 + Zeile 2
└── partition_bar.py      # PartitionLegendWidget: 2 Zeilen, entry_rects/entry_at, Tooltip-Ereignis

tests/
├── test_partition_layout.py   # Zeilen, Beschreibungen, Tooltip-Text
├── test_partition_bar.py      # Höhe, Zeilenlage, Trefferprüfung, Tooltip, kein Fokus
└── test_main_window.py        # nur falls betroffen
```

**Structure Decision**: Bestehende Einzelprojektstruktur; keine neuen Module.

## Complexity Tracking

Keine Verstöße.
