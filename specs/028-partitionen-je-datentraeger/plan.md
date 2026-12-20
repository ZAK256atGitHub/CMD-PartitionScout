# Implementation Plan: Lage der Partitionen je Datenträger prüfen

**Branch**: `nicht erstellt` (Arbeit auf `master`) | **Date**: 2026-12-16 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/028-partitionen-je-datentraeger/spec.md`

## Summary

Partitionen, die ganz oder teilweise auf einem Bereich ohne passende Daten liegen, bekommen einen einheitlichen Hinweis. Die Fälle sind: hinter dem Ende ihrer Datei, auf einem fehlenden Datenträger, auf einem Datenträger außerhalb der Laufwerkstabelle bzw. hinter deren Ende, und hinter dem Ende aller Dateien. Eine neue reine Funktion `partition_placements` in `disk_set.py` leitet die Gründe aus denselben Abschnitten ab, die die Grafik zeichnet (research R2/R3). Das Analyse-Log (Schritt „Partitionstabelle lesen“), der Tooltip der Grafik und die Abdeckungsregel nutzen nur diese Funktion. Die Grafik markiert zusätzlich Teilstücke auf Datenträgern außerhalb der Laufwerkstabelle mit der gestrichelten Umrandung. Die Reihenfolge der Auswertung bleibt gleich. `build_open_log` berechnet die Gründe selbst, deshalb ändern sich `evaluate.py` und `analyse()` nur um die Rückgabe für die Tests (R7).

## Technical Context

**Language/Version**: Python (wie bisher, Anwendung und Tests)

**Primary Dependencies**: PySide6 (nur Tooltip und Umrandung in der Grafik); Logik ohne Qt

**Storage**: keine neuen Daten. Geändert: erwartete Hinweise von `luns_entfernt` (`tools/vice_testdata/scenarios/luns_entfernt.toml`, `test_data/real/luns_entfernt.expected.json`)

**Testing**: pytest

- `tests/test_disk_set.py`: `partition_placements` für alle Gründe (synthetisch mit `tests/lun_fixtures.py` und an echten Abbildern), Zusammenfassen, Sortierung, keine Gründe bei 0 Blöcken und toleriertem Loch, `truncated` außerhalb der Laufwerkstabelle
- `tests/test_partition_layout.py`: Tooltip mit `placement_notes`, alter Tooltip ohne
- `tests/test_analysis_log.py`: Log-Einträge der Fälle aus quickstart.md, Glossar, bisherige „reicht über“-Tests umstellen; `analyse()` gibt `placements` zurück
- `tests/log_coverage.py`: Regel je Partition (research R8)
- `tests/mutations.py`, `tests/test_mutations.py`: Merkmal `beyond` aus den Gründen, Katalogeinträge `dhd-halbiert`, `s10-fehlt` ohne `open_item`, übrige prüfen
- `tests/test_real_images.py`: `luns_entfernt` mit den neuen erwarteten Hinweisen; Test ohne `.s10`
- `tests/test_main_window.py`: Umrandung und Tooltip für `luns_entfernt`

**Target Platform**: Linux, macOS, Windows (Desktop)

**Project Type**: Desktop-Anwendung (`src/cmd_partitionscout/`)

**Performance Goals**: Testsuite höchstens 5 s langsamer (SC-005). `partition_placements` baut die Segmente je Datenträger einmal zusätzlich; bei `viele_luns` (56 Datenträger) liegt das im Millisekundenbereich.

**Constraints**: Analyse-Log nach CLAUDE.md mitziehen; Grafik und Log aus derselben Quelle; `test_data/` nur bei `luns_entfernt.expected.json` ändern

**Scale/Scope**: 4 Quelldateien in `src/`, 1 Szenariodatei, 1 Sollwertdatei, ca. 8 Testdateien

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` ist noch die unausgefüllte Vorlage; es gelten die Regeln aus `CLAUDE.md`:

| Regel | Erfüllt |
|---|---|
| Neues Feature mit vollem Spec-Kit-Durchlauf | ja (specify mit Klärungen, plan; tasks und implement folgen) |
| Analyse-Log mitziehen bei Änderungen der Auswertung | ja: Log-Einträge (R8), `GLOSSARY`, Abdeckungstest, Nachbildungen geprüft (R7: `evaluate.py` und `analyse()` bekommen die Hinweise über `build_open_log`; `analyse()` gibt zusätzlich `placements` zurück) |
| Betroffene Module laut CLAUDE.md | `disk_set.py` (neue Funktion, `truncated`), `partition_table.py` unverändert (R6), Reihenfolge in `MainWindow._show_disk_set` unverändert |
| Nur lokal arbeiten, nicht pushen, direkt auf `master` | ja |
| Offene Punkte in `docs/OFFENE_PUNKTE.md` | ja, FR-013 |

Nach Phase 1 erneut geprüft: keine Verstöße.

## Project Structure

### Documentation (this feature)

```text
specs/028-partitionen-je-datentraeger/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── placement.md
├── checklists/
│   └── requirements.md
└── tasks.md             # folgt mit /speckit-tasks
```

### Source Code (repository root)

```text
src/cmd_partitionscout/
├── disk_set.py          # PlacementReason, partition_placements, build_disk_segments(placements=…), truncated außerhalb der Tabelle
├── partition_layout.py  # DiskSegment.placement_notes, segment_tooltip
├── analysis_log.py      # _step_partition_table mit Gründen, GLOSSARY „nicht erreichbar“
└── main_window.py       # partition_placements für die Segmente

tests/
├── log_coverage.py, test_analysis_log.py, test_disk_set.py, test_partition_layout.py,
├── test_real_images.py, test_main_window.py, mutations.py, test_mutations.py

tools/vice_testdata/
├── scenarios/luns_entfernt.toml   # expected_hints
└── evaluate.py                    # keine Pipeline-Änderung (R7)

test_data/real/luns_entfernt.expected.json   # expected_hints
docs/OFFENE_PUNKTE.md                         # zwei Punkte abhaken
```

**Structure Decision**: bestehende Struktur. Die Logik kommt nach `disk_set.py`, weil dort Datenträger und Teilstücke schon modelliert sind.

## Complexity Tracking

Keine Verstöße.
