# Implementation Plan: „Über“-Fenster

**Branch**: `nicht erstellt` (Arbeit auf `master`) | **Date**: 2026-12-18 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/032-ueber-fenster/spec.md`

## Summary

Die Menüleiste bekommt rechts neben „Datei“ ein Menü „Hilfe“ mit „Über CMD PartitionScout“ und „Über Qt“. Der erste Eintrag öffnet einen neuen modalen Dialog `AboutDialog` (neues Modul `about_dialog.py`) mit zwei Reitern: „Über“ zeigt Name, Version (aus den Paket-Metadaten), Kurzbeschreibung, Copyright, Lizenz und die technischen Angaben (Python, Qt, PySide6, Betriebssystem) samt Schaltfläche „Kopieren“; „Lizenzen“ zeigt links eine Liste der ausgelieferten Software, rechts den Lizenztext des gewählten Eintrags. Die Inhalte kommen aus einem Qt-freien Modul `about_info.py`, das Version, technische Angaben, Kopiertext und die Liste der Lizenzhinweise liefert; die Lizenztexte (MIT, LGPL v3, GPL v3) liegen als Paketdaten unter `src/cmd_partitionscout/licenses/` und werden mit `importlib.resources` gelesen. „Über Qt“ ruft `QMessageBox.aboutQt` auf. Beide Aktionen bekommen Menü-Rollen, damit macOS sie ins Anwendungsmenü verschiebt. Das Analyse-Log ist nicht betroffen.

## Technical Context

**Language/Version**: Python 3.10 oder neuer

**Primary Dependencies**: PySide6 (QDialog, QTabWidget, QListWidget, QPlainTextEdit, QMessageBox.aboutQt, QGuiApplication.clipboard); Standardbibliothek `importlib.metadata`, `importlib.resources`, `platform`

**Storage**: Lizenztexte als Paketdaten (`src/cmd_partitionscout/licenses/*.txt`), über `[tool.setuptools.package-data]` ausgeliefert

**Testing**: pytest (Qt offscreen); neues `tests/test_about_info.py` (ohne Qt) und `tests/test_about_dialog.py`; Ergänzungen in `tests/test_main_window.py`

**Target Platform**: Linux, Windows, macOS

**Project Type**: Desktop-Anwendung

**Performance Goals**: Fenster öffnet in unter 1 Sekunde (SC-001); Lizenztexte zusammen rund 50 KB, werden erst beim Öffnen gelesen

**Constraints**: Oberfläche deutsch, Lizenztexte im Original (FR-009); kein Netz nötig (FR-005); kein Tastenkürzel (FR-010); Zustand des Hauptfensters bleibt unverändert (FR-007); ruff-Komplexität höchstens 15, mypy sauber

**Scale/Scope**: 2 neue Quellmodule, 3 Lizenzdateien, Änderung an `main_window.py` und `pyproject.toml`, 2 neue Testmodule

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` ist noch die unausgefüllte Vorlage und enthält keine Prinzipien. Maßgeblich sind die Regeln aus `CLAUDE.md`:

| Regel | Prüfung |
|---|---|
| Spec-Kit-Durchlauf für neue Features | eingehalten (specify → clarify → plan) |
| Analyse-Log mitziehen, wenn die Auswertung sich ändert | Auswertung unverändert; FR-008: kein Log-Eintrag, kein Glossarbegriff. `analyse_disk_set` und `analysis_log/` bleiben unberührt |
| Kommentare und Namen englisch, Oberfläche deutsch | Code englisch, alle sichtbaren Texte deutsch, Lizenztexte im Original |
| Nicht pushen, nur lokal | eingehalten |

Ergebnis: bestanden, vor und nach Phase 1.

## Project Structure

### Documentation (this feature)

```text
specs/032-ueber-fenster/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── about-dialog.md
└── tasks.md             # /speckit-tasks
```

### Source Code (repository root)

```text
src/cmd_partitionscout/
├── about_info.py        # neu: Version, technische Angaben, Kopiertext, Lizenzhinweise (ohne Qt)
├── about_dialog.py      # neu: AboutDialog mit Reitern „Über“ und „Lizenzen“
├── licenses/            # neu: Paketdaten
│   ├── MIT.txt          # Kopie von LICENSE (ein Test hält beide gleich)
│   ├── LGPL-3.0.txt     # offizieller Text der FSF
│   └── GPL-3.0.txt      # offizieller Text der FSF
└── main_window.py       # Menü „Hilfe“, Aktionen about_action / about_qt_action

pyproject.toml           # [tool.setuptools.package-data] für licenses/*.txt

tests/
├── test_about_info.py   # neu
├── test_about_dialog.py # neu
└── test_main_window.py  # Menü „Hilfe“, Zustand bleibt unverändert
```

**Structure Decision**: Wie bisher ein Paket unter `src/cmd_partitionscout/`. Die Inhalte (Qt-frei, gut testbar) sind von der Darstellung getrennt, so wie `analysis_log/` vom `analysis_log_view.py`.

## Complexity Tracking

Keine Verstöße.
