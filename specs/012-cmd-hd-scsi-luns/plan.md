# Implementation Plan: CMD-HD-Images mit weiteren SCSI-LUN-Dateien

**Branch**: `nicht erstellt` (Arbeit auf `master`) | **Date**: 2026-12-11 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/012-cmd-hd-scsi-luns/spec.md`

## Summary

Beim Öffnen einer `.dhd` sucht ein neues Qt-freies Modul `disk_set.py` die LUN-Dateien nach der VICE-Namensregel, liest die Laufwerkstabelle aus dem Konfigurationsblock und baut daraus eine Liste von Datenträgern (ID/LUN, Datei oder „fehlt“, Start im CMD-Blockraum, eigener Bereich, angezeigte Länge, Hinweise). Dieselbe Schicht zerlegt die Partitionen der `.dhd`-Partitionstabelle in Teile je Datenträger und erzeugt pro Datenträger die Belegungsabschnitte (Partitionsteil, „Nicht zugeordnet“, „Nicht vorhanden“, „Überlappt“) auf lokalen Blöcken. `ProjectFileManager` sperrt alle Dateien atomar. `DiskView` erhält eine Scrollfläche, einen vierzeiligen Infobereich mit Hinweisen und `ensure_key_visible`. `PartitionBarWidget` zeichnet die neuen Abschnittsarten (rote Schraffur, Überlagerung, „(Teil x/n)“). `PartitionTableView` bekommt die Spalten „Volume“ und „Layout“ vorne.

## Technical Context

**Language/Version**: Python 3.10 oder neuer

**Primary Dependencies**: PySide6 (QScrollArea, QPainter); bestehende Module `dhd_analysis`, `partition_table`, `partition_layout`, `partition_bar`, `disk_view`, `disk_model`, `project_file`, `file_lock`

**Storage**: Keine; Dateien werden nur gelesen und gesperrt

**Testing**: pytest mit Qt-offscreen; synthetische LUN-Sets in `tmp_path`; Tests mit `test_data/drive56/` werden übersprungen, wenn der Ordner fehlt

**Target Platform**: Linux, Windows, macOS

**Project Type**: Desktop-Anwendung

**Performance Goals**: Öffnen von 56 Dateien inkl. Aufbau der Ansicht ≤ 2 s (SC-006); es werden nur Dateigrößen ermittelt, keine LUN-Inhalte gelesen

**Constraints**: Rein lesend; Platzhalter dürfen das Fenster nicht vergrößern (004/005); Auswahlregeln aus 010 bleiben

**Scale/Scope**: bis 56 Datenträger, bis 254 Partitionen; 1 neues Modul, Erweiterungen in 7 bestehenden Modulen

## Constitution Check

Die Projektverfassung enthält nur Platzhalter und legt keine verbindlichen Regeln fest.

**Vor dem Entwurf:** PASS – keine Dateiänderungen, deutsche UI-Texte, pytest offscreen, lokale Arbeit auf `master` ohne Commit (CLAUDE.md).

**Nach dem Entwurf:** PASS – Logik Qt-frei testbar in `disk_set.py`; UI-Änderungen bleiben in den bestehenden Widgets.

## Project Structure

### Documentation (this feature)

```text
specs/012-cmd-hd-scsi-luns/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── disk-set.md
│   └── multi-disk-view.md
└── tasks.md
```

### Source Code (repository root)

```text
src/cmd_partitionscout/
├── disk_set.py              # NEU: LUN-Suche, Laufwerkstabelle, Datenträgerliste, Partitionsteile, Abschnitte
├── project_file.py          # Sperren aller Dateien mit Rollback, failed_path
├── partition_table.py       # available_end_bytes für extends_beyond_file_end
├── partition_layout.py      # neue Abschnittsarten, Keys je Datenträger, Teil-Beschriftung, Tooltips, Legende
├── partition_bar.py         # rote Schraffur, Überlagerung, Legendeneintrag
├── disk_model.py            # VirtualDisk: ID/LUN, Dateiname, fehlt, angezeigte Größe, Hinweise, Abschnitte
├── disk_view.py             # QScrollArea, vierzeiliger Infobereich, Tooltip, ensure_key_visible
├── partition_table_view.py  # Spalten Volume/Layout
└── main_window.py           # Öffnen über disk_set, Meldung mit LUN-Dateiname, Scrollen bei Tabellenauswahl

tests/
├── lun_fixtures.py          # NEU: Erzeugen synthetischer DHD/LUN-Sets
├── test_disk_set.py         # NEU
├── test_project_file.py     # erweitert
├── test_partition_layout.py # erweitert
├── test_partition_bar.py    # erweitert
├── test_disk_view.py        # erweitert
├── test_partition_table_view.py # Spalten angepasst
└── test_main_window.py      # drive56: 55 Zeilen, neue Spalten, Mehrdatenträger-Szenarien
```

**Structure Decision**: Einzelprojekt wie bisher; die gesamte Fachlogik liegt Qt-frei in `disk_set.py` und `partition_layout.py`.

## Complexity Tracking

Keine Verstöße.
