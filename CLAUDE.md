# Hinweise für Claude

## Git

- Arbeitsweise seit dem 21.12.2026 (Spec 034, `docs/VEROEFFENTLICHEN.md`): Gearbeitet wird im **Klon des öffentlichen Repos** auf dem lokalen Branch `develop`, ohne Feature-Branches (Spec-Feld „Feature Branch: nicht erstellt“). Nur `master` ist öffentlich.
- **`develop` wird nie gepusht.** Nach GitHub gelangt ein Stand ausschließlich mit `python -m tools.publish an_GitHub_senden "Nachricht"` (englisch) und nur auf ausdrücklichen Wunsch des Entwicklers. Kein `git push` von Hand, nie `--no-verify`, nie Force-Push, keine Pull Requests.
- **Tags** (Spec 038) nur mit `python -m tools.publish release_erstellen` und nur auf ausdrücklichen Wunsch des Entwicklers; keine Tags von Hand, vorhandene Tags nie ändern oder löschen. Der Befehl setzt den Versions-Tag `vX.Y.Z` aus `pyproject.toml` auf den gesendeten `master`; der Workflow `release.yml` baut daraus das Release (Ablauf in `docs/VEROEFFENTLICHEN.md`).
- Commits nur auf `develop` und nur auf ausdrücklichen Wunsch; `master` verändert nur `an_GitHub_senden`.
- Das bisherige Repo mit der vollen Historie (Ordner `~/Projekte/CMD-PartitionScout-Archiv`, bis 21.12.2026 `CMD PartitionScout`, ohne `origin`) ist Archiv: dort nicht mehr arbeiten, **niemals pushen** und kein Remote eintragen.

## Sprache

- Kommentare und Docstrings im Code sind **englisch**, in `src/`, `tools/` und `tests/` (entschieden am 17.12.2026). Namen im Code ebenfalls englisch.
- **Deutsch** bleiben alles, was Anwender sehen (Oberfläche, Analyse-Log, Glossar, Tooltips), die Meldungen und Ausgaben des Testdaten-Generators sowie Specs, Docs, `README.de.md` und diese Datei.
- `README.md` ist **englisch** (Startseite auf GitHub), `README.de.md` die deutsche Fassung; beide verlinken oben aufeinander und werden immer gemeinsam geändert (entschieden am 18.12.2026). `docs/TESTS.md` bleibt nur deutsch. Zitate solcher Texte in Kommentaren bleiben im Original.
- Commit-Nachrichten sind englisch.

## Neue Features

- Jedes neue Feature wird mit dem kompletten GitHub-Spec-Kit-Durchlauf umgesetzt: Spezifikation (`speckit-specify`), bei Bedarf Klärung (`speckit-clarify`), Plan (`speckit-plan`), Aufgaben (`speckit-tasks`), bei Bedarf Konsistenzprüfung (`speckit-analyze`), dann Umsetzung (`speckit-implement`). Nicht direkt mit Code beginnen.
- Das gilt auch für Entwicklerwerkzeuge wie den Testdaten-Generator `tools/vice_testdata/`: Jedes neue Feature daran bekommt ebenfalls den kompletten Spec-Kit-Durchlauf.
- Kleine Bugfixes und Refactorings sind keine neuen Features und brauchen keinen Spec-Kit-Durchlauf.

## Offene Punkte

- Die Liste offener Punkte (organisatorisch und geplante Features) steht in `docs/OFFENE_PUNKTE.md`. Neue offene Punkte dort eintragen, erledigte abhaken.

## Analyse-Log (Spec 017)

- Der Reiter „Analyse“ beschreibt Schritt für Schritt, wie eine geöffnete Datei ausgewertet wird. Das Log wird im Paket `src/cmd_partitionscout/analysis_log/` aus den Ergebnisobjekten der Auswertung aufgebaut, es liest selbst keine Datei. Je Gruppe von Schritten gibt es ein Modul (Spec 031): `steps_open.py` (Schritte 1–4, zu `project_file.py` und `dhd_analysis.py`), `steps_config.py` (5–6, zu `dev_block.py`), `steps_partitions.py` (7, zu `partition_table.py`), `steps_layout.py` (8–10, zu `disk_set.py`), dazu `build.py` (Gesamtablauf), `export.py` (Text und Markdown), `glossary.py`, `drafts.py` und `model.py`.
- Vergleichsdateien `tests/snapshots/analysis_log-*.json` halten das ganze Log fest (Spec 031). Ändert sich das Log gewollt, werden sie mit `CMD_PS_UPDATE_SNAPSHOTS=1` neu geschrieben und im Diff geprüft.
- **Jede Änderung an der Auswertung muss das Analyse-Log mitziehen**, damit Log und Ansichten nicht auseinanderlaufen. Das betrifft insbesondere:
  - `project_file.py` (Öffnen, Sperren, `OpenAttempt`)
  - `dhd_analysis.py` (Signatursuche, `signature_candidates`)
  - `dev_block.py` (Konfigurationsblock, Slot-Status)
  - `disk_set.py` (Laufwerkstabelle, Anordnung, `DiskNote`-Hinweise, Aufteilung der Partitionen)
  - `partition_table.py` (Partitionstabelle, `entry_decision`, `overlapping_pairs`)
  - die Reihenfolge der Auswertung in `analyse_disk_set` (`disk_set_analysis.py`, ohne Qt). Sie steht nur dort: Das Hauptfenster (`MainWindow._show_disk_set`), der Testdaten-Generator (`tools/vice_testdata/evaluate.py`, Spec 021) und die Tests (`analyse()` in `tests/test_analysis_log.py`) rufen sie auf und bauen sie nicht nach. Neue Ergebnisse der Auswertung kommen als Feld in `DiskSetAnalysis`
- Dazu gehört: neue oder geänderte Schritte, Entscheidungen, Hinweise oder Abbrüche als Log-Einträge mit passender Stufe (Info/Hinweis/Fehler) und, wo sinnvoll, mit Sprungziel aufnehmen; neue Fachbegriffe ins `GLOSSARY`; die Tests in `tests/test_analysis_log.py` anpassen (insbesondere den Abdeckungstest, dass jeder Hinweis der Ansichten auch im Log steht).
- Bei neuen Features mit Spec Kit: in Spec, Plan und Aufgaben ausdrücklich prüfen, ob das Analyse-Log betroffen ist.
