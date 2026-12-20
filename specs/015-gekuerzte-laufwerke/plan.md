# Implementation Plan: Gekürzt eingetragene Laufwerke („Nicht genutzt“)

**Branch**: `nicht erstellt` (Arbeit auf `master`) | **Date**: 2026-12-12 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/015-gekuerzte-laufwerke/spec.md`

## Summary

Die Abschnittsart `OVERLAP_KIND` („Überlappt“, gelb) wird durch `UNUSED_KIND` („Nicht genutzt“, mittelgrau mit Kreuzschraffur) ersetzt. `build_disk_layouts` ersetzt den Warnhinweis `OVERLAPS_NEXT` durch den neutralen Hinweis `SHORTENED` („gekürzt eingetragen (N Blöcke ungenutzt)“, `DiskNote.warning = False`); die Ansicht zeigt neutrale Hinweise ohne „⚠“ in grauer Schrift. `build_disk_segments` bekommt für Partitionsteile des letzten Datenträgers hinter dem Bereichsende, aber innerhalb der Datei, eine Kreuzschraffur-Überlagerung (`unused_from_blocks`) samt „⚠“. Die Stauchung (`compress_unstored`) umfasst künftig „Nicht gespeichert“ und „Nicht genutzt“ gemeinsam. Legende, Beschriftung und Tooltip werden ergänzt.

## Technical Context

**Language/Version**: Python 3.10 oder neuer

**Primary Dependencies**: PySide6; bestehende Module `disk_set`, `partition_layout`, `partition_bar`, `disk_view`

**Storage**: Keine; Dateien werden nur gelesen

**Testing**: pytest (Qt offscreen); synthetische Sets über `tests/lun_fixtures.py` (`build_dhd(..., table_end=...)`)

**Target Platform**: Linux, Windows, macOS

**Project Type**: Desktop-Anwendung

**Performance Goals**: unverändert (≤ 2 s für 56 Dateien)

**Constraints**: Rein lesend; Begriff „Laufwerkstabelle“; Regeln aus 010/012/013 (Mindestbreite, Auswahl, Partitionszuordnung, 1-Block-Lücke hinter der Datei) bleiben

**Scale/Scope**: 4 Quellmodule, 4–5 Testmodule

## Constitution Check

Die Projektverfassung enthält nur Platzhalter und legt keine verbindlichen Regeln fest.

**Vor dem Entwurf:** PASS – keine Dateiänderungen, deutsche UI-Texte, lokale Arbeit auf `master` ohne Commit/Push (CLAUDE.md).

**Nach dem Entwurf:** PASS – Logik bleibt Qt-frei in `disk_set.py`/`partition_layout.py` und ohne GUI testbar; keine neuen Module.

## Project Structure

### Documentation (this feature)

```text
specs/015-gekuerzte-laufwerke/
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
├── disk_set.py           # SHORTENED statt OVERLAPS_NEXT, UNUSED_KIND, unused_from_blocks
├── partition_layout.py   # UNUSED_KIND/LABEL/COLOR, Stauchung, Beschriftung, Tooltip, Legende
├── partition_bar.py      # Kreuzschraffur für Abschnitt, Überlagerung und Legende
└── disk_view.py          # neutrale Hinweise ohne „⚠“ in grauer Schrift

tests/
├── test_disk_set.py
├── test_partition_layout.py
├── test_partition_bar.py
├── test_disk_view.py
└── test_main_window.py   # nur falls betroffen
```

**Structure Decision**: Bestehende Einzelprojektstruktur; keine neuen Module.

## Complexity Tracking

Keine Verstöße.
