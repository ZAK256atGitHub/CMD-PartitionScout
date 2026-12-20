# Implementation Plan: Partitionstabelle an Referenz (DirMaster) angleichen

**Branch**: `nicht erstellt` (Feature-Verzeichnis `009-fix-partitionstabelle-referenz`) | **Date**: 2026-12-11 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/009-fix-partitionstabelle-referenz/spec.md`

## Summary

Die Partitionstabelle zeigt zwei Fehler:

- Die Spalte „Partitions-ID“ zeigt die fortlaufende interne ID ab 1 statt der Tabellenposition ab 0.
- Partitionen, deren Datenbereich über das physische Dateiende hinausreicht, werden verworfen.

Technischer Ansatz:

1. `PartitionTableView` zeigt in Spalte 0 `PartitionEntry.partition_number`, das der Parser bereits korrekt aus Sektorindex × 8 + Slot berechnet. Die interne `partition_id` bleibt als `UserRole`-Daten erhalten.
2. `read_partition_table` verwirft solche Einträge nicht mehr. Es setzt ein neues Feld `extends_beyond_file_end` und protokolliert eine Warnung mit der Partitionsnummer.
3. Die Warnung bei überlappenden Partitionen nennt ebenfalls Partitionsnummern.
4. Regressionstests kommen hinzu:
   - für `test_data/drive56.dhd`, immer aktiv;
   - für `test_data/empty_x64sc_.dhd`, wird übersprungen, wenn die Datei fehlt;
   - ein synthetisches, gekürztes Image mit derselben Struktur.

   Eingecheckt werden nur die Referenzbilder. `empty_x64sc_.dhd` bleibt lokal und kommt in `.gitignore`.

## Technical Context

**Language/Version**: Python ≥ 3.10

**Primary Dependencies**: PySide6 ≥ 6.8

**Storage**: Dateien (DHD-Images, nur lesend)

**Testing**: pytest ≥ 8.0 (strikte ResourceWarning-Prüfung laut `pyproject.toml`)

**Target Platform**: Desktop (Linux, Windows)

**Project Type**: desktop-app (Single Project, `src/cmd_partitionscout`)

**Performance Goals**: Keine neuen. Das Einlesen bleibt auf maximal 32 Tabellensektoren begrenzt.

**Constraints**: Die Anzeige bleibt rein lesend (Spec 008). Die Einleseregeln aus Spec 007 für Verkettung und Tabellensektoren bleiben unverändert.

**Scale/Scope**: 3 Quelldateien, 2–3 Testdateien, 2 neue Referenzbilder, 1 `.gitignore`-Eintrag

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` enthält nur die unausgefüllte Vorlage und definiert keine verbindlichen Prinzipien. Es gibt daher keine Gates, die verletzt werden könnten. Die in bisherigen Features gelebten Praktiken werden eingehalten:

- Tests zuerst für das geänderte Verhalten.
- Kleine, gezielte Änderungen.
- Keine neuen Abhängigkeiten.

**Ergebnis**: PASS (vor Phase 0 und nach Phase 1).

## Project Structure

### Documentation (this feature)

```text
specs/009-fix-partitionstabelle-referenz/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── partition-table-view.md
└── tasks.md             # /speckit-tasks
```

### Source Code (repository root)

```text
src/cmd_partitionscout/
├── partition_model.py        # PartitionEntry: neues Feld extends_beyond_file_end
├── partition_table.py        # Dateiende-Filter entfernen, Warnung, Überlappungs-Log mit Nummer
└── partition_table_view.py   # Spalte 0 = partition_number

tests/
├── test_partition_table.py        # Dateiende-Test umkehren, Test für empty_x64sc_.dhd
├── test_partition_table_view.py   # Spalte 0 erwartet partition_number
└── test_main_window.py            # optional: GUI-Regression mit beiden Testdateien

test_data/
├── drive56.dhd / drive56.png        # versioniert
├── empty_x64sc_.png                 # versioniert
└── empty_x64sc_.dhd                 # nur lokal, in .gitignore

.gitignore                           # + test_data/empty_x64sc_.dhd
```

**Structure Decision**: Die bestehende Single-Project-Struktur wird beibehalten. Es kommen keine neuen Module hinzu.

## Complexity Tracking

Keine Verletzungen, daher kein Eintrag.
