# Implementation Plan: DevBlock-Anzeige

**Branch**: `nicht erstellt` (Arbeit auf `master`) | **Date**: 2026-12-12 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/014-devblock-anzeige/spec.md`

## Summary

Ein neues Qt-freies Modul `dev_block.py` liest den Konfigurationsblock `X*$200 + $0400–$05FF` (`read_config_block`) und dekodiert ihn vollständig (`parse_dev_block`): vier OS-Einträge, Geräteparameter, Signatur sowie 56 Slots mit Rohwerten und Status. `build_drive_rows` verbindet die Slots mit den vorhandenen `DiskLayout`s (Datei, Dateigröße, Hinweise, Zusatzzeilen). Das neue Widget `DevBlockView` zeigt Feldbaum, Laufwerksliste und Hex-Dump mit Hervorhebung. `DiskView` bekommt eine von der Partitionsauswahl unabhängige Datenträgermarkierung samt Klick-Signal. `MainWindow` ersetzt die Tabelle oben durch ein `QTabWidget` „Partitionen“/„DevBlock“ und verbindet die Auswahl in beide Richtungen.

## Technical Context

**Language/Version**: Python 3.10 oder neuer

**Primary Dependencies**: PySide6; bestehende Module `dhd_analysis`, `disk_set`, `disk_layout` (`format_size`), `disk_view`, `main_window`

**Storage**: Keine; Dateien werden nur gelesen

**Testing**: pytest (Qt offscreen); synthetische Images über `tests/lun_fixtures.py` (erweitert um `config` und `raw_slots`); `test_data/drive56.dhd`, `empty_x64sc_.dhd` und `test_data/drive56/` optional (Tests werden übersprungen, wenn sie fehlen)

**Target Platform**: Linux, Windows, macOS

**Project Type**: Desktop-Anwendung

**Performance Goals**: ein zusätzlicher Lesezugriff von 512 Byte; Öffnen von `drive56/` weiterhin ≤ 2 s (SC-005)

**Constraints**: Rein lesend; deutsche UI-Texte; Begriff „Laufwerkstabelle“; keine Erwähnung der 55-Geräte-Grenze (Spec 013 FR-017); Anordnung und Hinweise aus 012/013 bleiben unverändert

**Scale/Scope**: 2 neue Quellmodule, 2 geänderte Quellmodule, 2 neue und 3 erweiterte Testmodule

## Constitution Check

Die Projektverfassung enthält nur Platzhalter und legt keine verbindlichen Regeln fest.

**Vor dem Entwurf:** PASS – keine Dateiänderungen, lokale Arbeit auf `master` ohne Commit/Push (CLAUDE.md).

**Nach dem Entwurf:** PASS – die Dekodierung bleibt Qt-frei und ohne GUI testbar; `read_drive_map`/`build_disk_layouts` bleiben unverändert.

## Project Structure

### Documentation (this feature)

```text
specs/014-devblock-anzeige/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── dev-block.md
│   └── dev-block-view.md
├── checklists/
│   └── requirements.md
└── tasks.md              # /speckit-tasks
```

### Source Code (repository root)

```text
src/cmd_partitionscout/
├── dev_block.py          # NEU: read_config_block, parse_dev_block, build_drive_rows, Dataclasses
├── dev_block_view.py     # NEU: DevBlockView (Feldbaum, Laufwerksliste, Hex-Dump)
├── disk_view.py          # Datenträgermarkierung, DiskInformationFrame.clicked, disk_clicked
└── main_window.py        # QTabWidget, DevBlock füllen/leeren, Verknüpfung

tests/
├── lun_fixtures.py       # build_dhd(..., config=..., raw_slots=...)
├── test_dev_block.py     # NEU
├── test_dev_block_view.py# NEU
├── test_disk_view.py
└── test_main_window.py
```

**Structure Decision**: Bestehende Einzelprojektstruktur; zwei neue Module nach dem Muster Modell (Qt-frei) + View, wie `partition_table.py`/`partition_table_view.py`.

## Complexity Tracking

Keine Verstöße.
