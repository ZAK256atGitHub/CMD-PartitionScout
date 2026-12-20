# Contract: Paket `cmd_partitionscout.analysis_log`

**Feature**: [../spec.md](../spec.md) FR-004, FR-011 · **Research**: [../research.md](../research.md) R3

Aus der Datei `src/cmd_partitionscout/analysis_log.py` wird das Paket `src/cmd_partitionscout/analysis_log/`. Der Importpfad bleibt `cmd_partitionscout.analysis_log`.

## Öffentliche Namen (Weitergabe in `__init__.py`)

Alle Namen ohne Unterstrich auf oberster Ebene der bisherigen Datei MÜSSEN unter `cmd_partitionscout.analysis_log` erreichbar bleiben, mit gleichem Wert und gleichem Verhalten. Stand 17.12.2026:

| Name | Art | von außen genutzt von |
|---|---|---|
| `INFO`, `HINT`, `ERROR`, `SEVERITY_TEXTS` | Stufen | `analysis_log_view.py`, Tests, `tests/mutations.py`, `tests/log_coverage.py` |
| `TARGET_SLOT`, `TARGET_FIELD`, `TARGET_PARTITION`, `TARGET_DISK`, `TARGET_DELETED` | Sprungziele | `main_window.py`, `analysis_log_view.py`, Tests |
| `LogTarget`, `LogEntry`, `LogStep`, `AnalysisLog` | Datenklassen | `analysis_log_view.py`, `disk_set_analysis.py`, Tests |
| `GLOSSARY` | Glossar | Tests |
| `build_open_log`, `build_failed_open_log` | Aufbau | `disk_set_analysis.py`, `main_window.py`, Tests |
| `log_to_text`, `log_to_markdown` | Export | `analysis_log_view.py`, Tests |
| `max_severity`, `SEVERITY_MARKS`, `TIME_FORMAT`, `SIGNATURE_SEARCH_LIMIT`, `MAX_SCSI_ID`, `MAX_LUN` | Hilfen und Konstanten | heute nur intern, bleiben trotzdem erreichbar |

`__init__.py` führt diese Namen in `__all__`. Unterstrich-Namen (`_step_*`, `_Step`, `_finish` …) sind nicht Teil des Vertrags und leben in den Untermodulen.

## Untermodule

| Modul | Zuständig für | Auswertung laut CLAUDE.md |
|---|---|---|
| `model.py` | Stufen, Sprungziele, Datenklassen | – |
| `glossary.py` | `GLOSSARY`, Erklärungen | – |
| `drafts.py` | Formatierhilfen, Entwürfe, Nummerierung, Schritt-Titel | – |
| `steps_open.py` | Schritte 1–4 | `project_file.py`, `dhd_analysis.py` |
| `steps_config.py` | Schritte 5–6 | `dev_block.py` |
| `steps_partitions.py` | Schritt 7 | `partition_table.py`, `disk_set.py` (Platzierung) |
| `steps_layout.py` | Schritte 8–10 | `disk_set.py` |
| `build.py` | Gesamtaufbau eines Logs | `disk_set_analysis.py` (Reihenfolge) |
| `export.py` | Text und Markdown | – |

Abhängigkeiten nur in eine Richtung: `model` ← `glossary` ← `drafts` ← `steps_*` ← `build`; `export` hängt von `model` und für das Zahlwort (`plural`) von `drafts` ab. Die Schritt-Module importieren sich nicht gegenseitig. Kein Modul importiert Qt.

## Garantien

- Für jede Eingabe liefern `build_open_log` und `build_failed_open_log` dasselbe `AnalysisLog` wie vorher; `log_to_text` und `log_to_markdown` liefern denselben Text (geprüft über `tests/snapshots/analysis_log-*.json`).
- Keine Funktion im Paket hat eine Komplexität über 15; kein Modul hat mehr als 400 Zeilen (SC-002).
