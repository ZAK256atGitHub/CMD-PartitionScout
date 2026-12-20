# Implementation Plan: Reste gelöschter Partitionen sichtbar machen

**Branch**: `nicht erstellt` (Arbeit auf `master`) | **Date**: 2026-12-17 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/029-geloeschte-partitionen/spec.md`

## Summary

Einträge der Partitionstabelle mit Typ-Byte `00`, in denen Name, Start oder Größe noch stehen, werden als **Rest einer gelöschten Partition** erkannt. Der Fall ist neu in `entry_decision` (research R1). Ein neuer Fall in der gemeinsamen Entscheidungsregel hält Parser und Analyse-Log zusammen. Gesammelt werden die Reste in einem eigenen Feld `PartitionTableResult.deleted`, getrennt von `partitions`. So bleiben Überlappung, Lageprüfung, Zuordnung und Zählung unberührt (R2).

Die Partitionstabelle zeigt Reste als kursive, gedämpfte Zeilen hinter den echten Partitionen, Typ „gelöscht“ (R4). Wählt man einen aus, deutet die Grafik seinen früheren Bereich mit einer blauen gestrichelten Umrandung an. Der Bereich kommt aus derselben Aufteilung wie bei Partitionen (`deleted_ranges` über `split_partitions`, R5).

Im Analyse-Log hat jeder Rest einen Info-Eintrag mit eigenem Sprungziel `TARGET_DELETED`. Die Zählung der leeren Einträge schließt Reste aus, und es gibt einen neuen Glossarbegriff (R6). Partitionen mit 0 Blöcken bekommen einen Hinweis im Log (R9). Die Reihenfolge der Auswertung bleibt gleich. `evaluate.py` und `analyse()` brauchen keine Pipeline-Änderung (R7), und die Sollwerte des Generators bleiben gleich.

## Technical Context

**Language/Version**: Python (wie bisher, Anwendung und Tests)

**Primary Dependencies**: PySide6 (Tabellenzeilen, Umrandung, Auswahl). Erkennung und Log ohne Qt

**Storage**: keine neuen Daten. `test_data/` und die Szenariodateien bleiben unverändert (R6, FR-012)

**Testing**: pytest

- `tests/test_partition_table.py`: `entry_decision` für leer/Rest/Name leer/nur reservierte Bytes; `read_partition_table` füllt `deleted` und lässt `partitions` und IDs unverändert; `deleted` leer bei Abbruch
- `tests/test_real_images.py`: Reste aller echten Abbilder (R1-Tabelle), Abgleich mit `scenario_values.deleted` von `geloescht`; Umstellung von `test_log_counts_deleted_entries_as_empty_entries` (R8)
- `tests/test_analysis_log.py`: Log-Einträge für Reste (Text, Stufe, Werte, Sprungziel), fehlerhafte Tabelle, Ergebnissatz, Glossar, Hinweis bei 0 Blöcken
- `tests/log_coverage.py`: Regeln für Reste und 0 Blöcke (R8)
- `tests/test_disk_set.py`: `deleted_ranges` (ein Datenträger, über eine Grenze, außerhalb, Größe 0)
- `tests/test_partition_table_view.py`: Rest-Zeilen (Reihenfolge, Spalten, Schrift, Tooltip), Signale, Auswahl
- `tests/test_partition_bar.py`, `tests/test_disk_view.py`: `deleted_outline_rect` über Lücken und verkürzte Abschnitte; Zurücksetzen bei Auswahl, Leeren und Neuaufbau
- `tests/test_main_window.py`: `geloescht` öffnen, Rest auswählen → Umrandung; Klick in die Grafik → weg; Log-Sprung zu Rest
- `tests/mutations.py`, `tests/test_mutations.py`: `typ-null` (ein Rest), `groesse-null` ohne `open_item`

**Target Platform**: Linux, macOS, Windows (Desktop)

**Project Type**: Desktop-Anwendung (`src/cmd_partitionscout/`)

**Performance Goals**: Testsuite höchstens 5 s langsamer (SC-005). Die Erkennung kostet je Eintrag einen Vergleich von drei Feldern (R10)

**Constraints**: Analyse-Log nach CLAUDE.md mitziehen. Ergebnis für echte Partitionen bei allen echten Abbildern unverändert (FR-002, SC-002). Keine Änderung an `test_data/`

**Scale/Scope**: 8 Quelldateien in `src/`, ca. 11 Testdateien, keine Werkzeugdatei außer einem Docstring in `evaluate.py`

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` ist noch die unausgefüllte Vorlage. Es gelten die Regeln aus `CLAUDE.md`:

| Regel | Erfüllt |
|---|---|
| Neues Feature mit vollem Spec-Kit-Durchlauf | ja (specify mit Klärungen im Dialog, plan; tasks und implement folgen) |
| Analyse-Log mitziehen bei Änderungen der Auswertung | ja: neue Log-Einträge mit Stufe und Sprungziel (R6), Hinweis bei 0 Blöcken (R9), `GLOSSARY` (R6), Abdeckungstest (R8), Nachbildungen geprüft (R7) |
| Betroffene Module laut CLAUDE.md | `partition_table.py` (`entry_decision`, `read_partition_table`), `disk_set.py` (`deleted_ranges`, nur lesend). `project_file.py`, `dhd_analysis.py`, `dev_block.py` unverändert. Reihenfolge in `MainWindow._show_disk_set` unverändert, deshalb auch `evaluate.py` und `analyse()` |
| Nur lokal arbeiten, nicht pushen, direkt auf `master` | ja |
| Offene Punkte in `docs/OFFENE_PUNKTE.md` | ja, FR-013 (zwei Punkte abhaken) |

Nach Phase 1 erneut geprüft: keine Verstöße.

## Project Structure

### Documentation (this feature)

```text
specs/029-geloeschte-partitionen/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── deleted-entries.md
├── checklists/
│   └── requirements.md
└── tasks.md             # folgt mit /speckit-tasks
```

### Source Code (repository root)

```text
src/cmd_partitionscout/
├── partition_model.py      # DeletedEntry, PartitionTableResult.deleted
├── partition_table.py      # ENTRY_DELETED in entry_decision, deleted in read_partition_table
├── disk_set.py             # deleted_ranges
├── analysis_log.py         # TARGET_DELETED, Rest-Einträge, Zählung, Ergebnissatz, 0 Blöcke, GLOSSARY
├── partition_table_view.py # Rest-Zeilen, DELETED_ROLE, deleted_entry_selected
├── partition_bar.py        # DELETED_OUTLINE_COLOR, set_deleted_range, deleted_outline_rect
├── disk_view.py            # show_deleted_ranges, Zurücksetzen
└── main_window.py          # deleted an Tabelle, Auswahl Rest → Umrandung, Log-Sprung TARGET_DELETED

tests/
├── log_coverage.py, test_partition_table.py, test_real_images.py, test_analysis_log.py,
├── test_disk_set.py, test_partition_table_view.py, test_partition_bar.py, test_disk_view.py,
├── test_main_window.py, mutations.py, test_mutations.py

tools/vice_testdata/evaluate.py   # nur Docstring (R7)
docs/OFFENE_PUNKTE.md             # zwei Punkte abhaken
```

**Structure Decision**: bestehende Struktur. Die Erkennung gehört zu `partition_table.py`, das Datenmodell zu `partition_model.py`, die Aufteilung auf Datenträger zu `disk_set.py`. Alles andere ist Darstellung.

## Complexity Tracking

Keine Verstöße.
