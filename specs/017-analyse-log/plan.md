# Implementation Plan: Analyse-Log

**Branch**: `nicht erstellt` (Arbeit auf `master`) | **Date**: 2026-12-12 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/017-analyse-log/spec.md`

## Summary

Ein neues Qt-freies Modul `analysis_log.py` baut nach jedem Öffnungsversuch aus denselben Ergebnisobjekten, mit denen die Ansichten gefüllt werden, ein strukturiertes Log (`AnalysisLog` → `LogStep` → `LogEntry`). Es enthält einfache deutsche Sätze, getrennte technische Werte, die Stufen Info/Hinweis/Fehler, Glossar-Erklärungen und optionale Sprungziele. Damit das ohne zweites Lesen der Dateien geht, werden drei Stellen minimal erweitert:

- `ProjectFileManager` merkt sich den Öffnungsversuch (`OpenAttempt`).
- `PartitionTableResult` behält bei einem Abbruch die gelesenen Sektoren und die Abbruchstelle.
- Die Entscheidungsregeln für Partitionseinträge, Überlappungen und Signaturkandidaten werden als reine Hilfsfunktionen herausgezogen, die Auswertung und Log gemeinsam nutzen.

Das neue Widget `AnalysisLogView` zeigt das Log als aufklappbaren Baum mit Kopieren und Speichern. `MainWindow` fügt den Reiter „Analyse“ hinzu, füllt bzw. leert ihn und setzt die Sprungziele über die bestehenden Auswahlwege um. Dafür erhält `DevBlockView` die neuen Methoden `select_slot` und `select_field`.

## Technical Context

**Language/Version**: Python 3.10 oder neuer

**Primary Dependencies**: PySide6; bestehende Module `project_file`, `dhd_analysis`, `dev_block`, `disk_set`, `partition_table`, `partition_model`, `disk_layout` (`format_size`), `dev_block_view`, `partition_table_view`, `disk_view`, `main_window`

**Storage**: Keine; nur das optionale Speichern des Logs als UTF-8-Textdatei auf Benutzerwunsch

**Testing**: pytest (Qt offscreen); synthetische Images über `tests/lun_fixtures.py`; Fake-Lock-Backend für fehlgeschlagenes Öffnen; `test_data/drive56.dhd`, `empty_x64sc_.dhd` und `test_data/drive56/` optional (Tests werden übersprungen, wenn sie fehlen)

**Target Platform**: Linux, Windows, macOS

**Project Type**: Desktop-Anwendung

**Performance Goals**: Der Aufbau des Logs ist reine Berechnung auf vorhandenen Objekten (unter 500 Einträge); das Öffnen von `drive56/` dauert weiterhin höchstens 2 s (SC-006)

**Constraints**: Kein zusätzlicher Dateizugriff beim Öffnen (FR-004); Verhalten und Rückgabewerte der bestehenden Analysefunktionen bleiben gleich; deutsche Texte; keine Erwähnung der 55-Geräte-Grenze (Spec 013 FR-017); Begriffe wie in Spec 012–016

**Scale/Scope**: 2 neue Quellmodule, 6 geänderte Quellmodule (`project_file`, `dhd_analysis`, `partition_model`, `partition_table`, `dev_block_view`, `main_window`), 2 neue und 5 erweiterte Testmodule

Offene Fragen: keine (siehe [research.md](research.md)).

## Constitution Check

Die Projektverfassung enthält nur Platzhalter und legt keine verbindlichen Regeln fest. Maßgeblich ist CLAUDE.md.

**Vor dem Entwurf:** PASS – lokale Arbeit auf `master`, kein Push, Commit nur auf Wunsch; keine Änderung an Image-Dateien.

**Nach dem Entwurf:** PASS – Log-Aufbau und Klartext bleiben Qt-frei und ohne GUI testbar. Die Analysefunktionen behalten ihre Ergebnisse (nur zusätzliche Felder bzw. gemeinsame Hilfsfunktionen), sodass die bestehenden Tests unverändert bleiben.

## Project Structure

### Documentation (this feature)

```text
specs/017-analyse-log/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── analysis-log.md
│   └── analysis-log-view.md
├── checklists/
│   └── requirements.md
└── tasks.md              # /speckit-tasks
```

### Source Code (repository root)

```text
src/cmd_partitionscout/
├── analysis_log.py       # NEU: Severity, LogTarget, LogEntry, LogStep, AnalysisLog, GLOSSARY,
│                         #      build_open_log, build_failed_open_log, log_to_text
├── analysis_log_view.py  # NEU: AnalysisLogView (Baum, Kopfzeile, Kopieren, Speichern, Sprungziele)
├── project_file.py       # OpenAttempt, last_attempt
├── dhd_analysis.py       # signature_candidates (von find_cmd_hd_signature genutzt)
├── partition_model.py    # PartitionTableResult.stop_offset
├── partition_table.py    # entry_decision, overlapping_pairs; location/sectors auch bei Abbruch
├── dev_block_view.py     # select_slot, select_field
└── main_window.py        # Reiter „Analyse“, Log füllen/leeren, _on_log_target

tests/
├── test_analysis_log.py      # NEU: Schritte, Stufen, Abdeckung der Hinweise, Glossar, Klartext
├── test_analysis_log_view.py # NEU: Baum, Aufklappzustand, Tooltips, Signal, Kopieren/Speichern
├── test_project_file.py      # last_attempt
├── test_partition_table.py   # stop_offset, entry_decision, overlapping_pairs
├── test_dhd_analysis.py      # signature_candidates
├── test_dev_block_view.py    # select_slot, select_field
└── test_main_window.py       # Reiter, Fehlschlag-Log, Sprungziele
```

**Structure Decision**: Bestehende Einzelprojektstruktur nach dem Muster Modell (Qt-frei) + View, wie `dev_block.py`/`dev_block_view.py`.

## Design-Entscheidungen (Kurzfassung)

| Thema | Entscheidung | Details |
|-------|--------------|---------|
| Quelle der Einträge | Aus Ergebnisobjekten abgeleitet, kein Recorder | research R1 |
| Öffnungsversuch | `OpenAttempt` in `ProjectFileManager` | R2 |
| Partitionstabelle | Abbruchstelle + gemeinsame Entscheidungsregel | R3 |
| Signatursuche | Kandidaten berechnet, ab 100 zusammengefasst | R4 |
| Darstellung | `QTreeWidget`, 4 Spalten, Icons und Farben | R6 |
| Fachbegriffe | Glossar, Erklärung beim ersten Auftreten | R7 |
| Weitergabe | `log_to_text`, Zwischenablage, UTF-8-Datei | R8 |
| Sprungziele | `LogTarget` + Signal, bestehende Auswahlwege | R9 |

## Complexity Tracking

Keine Verstöße.
