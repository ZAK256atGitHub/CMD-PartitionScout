---

description: "Task list for feature 032"
---

# Tasks: „Über“-Fenster

**Input**: Design documents from `/specs/032-ueber-fenster/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/about-dialog.md, quickstart.md

**Tests**: Ja – wie in den bisherigen Features werden automatische Tests (pytest, Qt offscreen) mitgeführt; Tests werden vor der jeweiligen Umsetzung geschrieben und müssen zunächst fehlschlagen.

**Analyse-Log (Spec 017)**: geprüft, nicht betroffen (spec.md FR-008, research.md R6); keine Aufgabe für `src/cmd_partitionscout/analysis_log/` oder `tests/test_analysis_log.py`. T016 prüft, dass dort nichts geändert wurde.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: kann parallel laufen (andere Datei, keine offene Abhängigkeit)
- **[Story]**: zugehörige User Story (US1, US2)

## Phase 1: Setup

**Purpose**: Lizenztexte als Paketdaten bereitstellen (research.md R2).

- [X] T001 Ordner `src/cmd_partitionscout/licenses/` anlegen mit `MIT.txt` (byte-gleiche Kopie von `LICENSE`), `LGPL-3.0.txt` (aus `/usr/share/common-licenses/LGPL-3`) und `GPL-3.0.txt` (aus `/usr/share/common-licenses/GPL-3`); SHA-256 der beiden GNU-Texte gegen research.md R2 prüfen (`e3a994d8…f5c23118`, `3972dc97…c6936986`)
- [X] T002 In `pyproject.toml` unter `[tool.setuptools.package-data]` `cmd_partitionscout = ["licenses/*.txt"]` eintragen, die Anwendung mit `pip install -e . -c requirements-lock.txt` neu installieren und prüfen, dass `importlib.resources.files("cmd_partitionscout") / "licenses" / "MIT.txt"` lesbar ist

**Checkpoint**: Lizenztexte sind über das Paket erreichbar.

## Phase 2: Foundational

Keine Aufgaben: Hauptfenster, Menüleiste und Testumgebung (Qt offscreen) existieren bereits.

## Phase 3: User Story 1 – Name, Version und Herkunft der Anwendung sehen (P1) 🎯 MVP

**Goal**: Menü „Hilfe“ mit „Über CMD PartitionScout“ und „Über Qt“; der modale Dialog zeigt im Reiter „Über“ Name, Version, Beschreibung, Copyright, Lizenz und technische Angaben mit „Kopieren“; der Zustand des Hauptfensters bleibt unverändert.

**Independent Test**: `window.about_action` auslösen (mit ersetztem `exec`): Dialog mit Titel „Über CMD PartitionScout“, Reiter 0 „Über“ aktiv, Texte wie in contracts/about-dialog.md; „Kopieren“ legt den Text aus data-model.md in die Zwischenablage; mit geöffnetem `luns_grenze` und gewählter Partition bleiben Auswahl, Ansichten und Analyse-Log gleich.

### Tests für User Story 1

- [X] T003 [P] [US1] Tests in `tests/test_about_info.py`: `application_version()` gleich `importlib.metadata.version("cmd-partitionscout")`; bei `PackageNotFoundError` (monkeypatch) „unbekannt“ (data-model.md `SystemInfo.application_version`); `system_info()` füllt `SystemInfo.python_version`, `SystemInfo.qt_version`, `SystemInfo.pyside_version`, `SystemInfo.operating_system` aus den Quellen in data-model.md; `copy_text()` liefert genau die fünf Zeilen im Format aus data-model.md
- [X] T004 [P] [US1] Tests in `tests/test_about_dialog.py`: Fenstertitel, modal, genau zwei Reiter „Über“ und „Lizenzen“, Reiter „Über“ beim Öffnen aktiv; Name, „Version …“, Beschreibung, Copyright, Lizenzsatz und technische Angaben wie in contracts/about-dialog.md; „Kopieren“ setzt die Zwischenablage auf `copy_text()`; „Schließen“ und Escape schließen den Dialog; alle sichtbaren Texte (Titel, Reiter, Schaltflächen, Beschriftungen) gleich den Sollwerten aus contracts/about-dialog.md (FR-009); Aufbau und Anzeige des Dialogs (bis vor `exec`) dauern unter 1 Sekunde (SC-001, gemessen mit `time.perf_counter`)
- [X] T005 [P] [US1] Tests in `tests/test_main_window.py`: Menü „Hilfe“ steht rechts neben „Datei“ mit „Über CMD PartitionScout“ und „Über Qt“ in dieser Reihenfolge, ohne Tastenkürzel, Rollen `AboutRole` und `AboutQtRole`; Menü „Datei“ unverändert; `about_action` öffnet `AboutDialog` (exec per monkeypatch ersetzt); `about_qt_action` ruft `QMessageBox.aboutQt` mit Titel „Über Qt“ (monkeypatch); `about_action` zweimal hintereinander auslösen: jedes Mal ein neuer Dialog, danach ist das Hauptfenster weiter bedienbar (Edge Case); mit geöffnetem `real_image("luns_grenze")`, gewählter Partition und gewähltem Reiter bleiben nach beiden Aktionen Sperre, Auswahl, Reiter und Analyse-Log unverändert (FR-007)

### Umsetzung für User Story 1

- [X] T006 [US1] `src/cmd_partitionscout/about_info.py` anlegen (ohne Qt-Widgets): `APPLICATION_NAME`, `application_version()`, `SystemInfo` und `system_info()` nach data-model.md `SystemInfo.application_version`, `SystemInfo.python_version`, `SystemInfo.qt_version`, `SystemInfo.pyside_version`, `SystemInfo.operating_system` sowie `copy_text(info)` (research.md R1, R4); T003 grün
- [X] T007 [US1] `src/cmd_partitionscout/about_dialog.py` anlegen: `AboutDialog(QDialog)` mit `tabs` („Über“ voll nach contracts/about-dialog.md, „Lizenzen“ zunächst leer), `QDialogButtonBox` „Schließen“, Schaltfläche „Kopieren“ über `QGuiApplication.clipboard()`, Startgröße 640 × 480 höchstens Bildschirmgröße (research.md R5); T004 grün
- [X] T008 [US1] In `src/cmd_partitionscout/main_window.py` Menü „Hilfe“ nach „Datei“ anlegen mit `self.about_action` (Rolle `AboutRole`, öffnet `AboutDialog(self).exec()`) und `self.about_qt_action` (Rolle `AboutQtRole`, `QMessageBox.aboutQt(self, "Über Qt")`), ohne Tastenkürzel (contracts/about-dialog.md); T005 grün

**Checkpoint**: „Über“-Fenster mit Reiter „Über“ und „Über Qt“ sind nutzbar und geprüft.

## Phase 4: User Story 2 – Lizenzhinweise der mitgelieferten Fremdsoftware lesen (P2)

**Goal**: Reiter „Lizenzen“ listet die Anwendung (MIT), Qt for Python, Qt (LGPL v3) und die GPL v3 mit Name, Version, Lizenz, Bezugsquelle und vollständigem, offline lesbarem Text.

**Independent Test**: Dialog öffnen, Reiter „Lizenzen“: vier Einträge, Zeile 0 gewählt mit MIT-Text gleich `LICENSE`; Auswahl wechseln ersetzt Lizenzbezeichnung, Link und Text; Text nur lesbar und scrollbar.

### Tests für User Story 2

- [X] T009 [P] [US2] Tests in `tests/test_about_info.py`: `license_notices()` liefert vier Einträge in der Reihenfolge aus data-model.md mit `LicenseNotice.name`, `LicenseNotice.version`, `LicenseNotice.license_name`, `LicenseNotice.source_url`, `LicenseNotice.text_file`; erster Eintrag die Anwendung mit `MIT.txt`; Versionen von PySide6, Shiboken und Qt wie research.md R3; `license_text()` liefert für jeden Eintrag nicht leeren Text; `MIT.txt` byte-gleich mit `LICENSE`; SHA-256 von `LGPL-3.0.txt` und `GPL-3.0.txt` wie research.md R2
- [X] T010 [P] [US2] Tests in `tests/test_about_dialog.py`: `license_list` hat einen Eintrag je `LicenseNotice` („Name Version“), Zeile 0 gewählt; `license_text` ist nur lesbar und zeigt den Text des gewählten Eintrags; Wechsel auf Zeile 1–3 ersetzt Lizenzbezeichnung, Link (öffnet extern, `openExternalLinks`) und Text; Dialog ist nicht größer als der verfügbare Bildschirm

### Umsetzung für User Story 2

- [X] T011 [US2] In `src/cmd_partitionscout/about_info.py` `LicenseNotice`, `license_notices()` und `license_text(notice)` ergänzen nach data-model.md `LicenseNotice.name`, `LicenseNotice.version`, `LicenseNotice.license_name`, `LicenseNotice.source_url`, `LicenseNotice.text_file`; Texte über `importlib.resources` (research.md R2, R3); T009 grün
- [X] T012 [US2] In `src/cmd_partitionscout/about_dialog.py` den Reiter „Lizenzen“ füllen: `license_list` oben, darunter Bezeichnung, Bezugsquelle als Link und `license_text` (`QPlainTextEdit`, nur lesen, Festbreitenschrift) in einem senkrechten Splitter; Auswahlwechsel aktualisiert alles (contracts/about-dialog.md); T010 grün

**Checkpoint**: Beide User Stories erfüllt.

## Phase 5: Polish & Cross-Cutting Concerns

- [X] T013 `python -m tools.check` ausführen: ruff (inkl. Komplexität ≤ 15), mypy und pytest grün
- [X] T014 Quickstart von Hand bzw. ohne Fenster nachstellen (specs/032-ueber-fenster/quickstart.md): Dialog mit beiden Reitern unter Xvfb rendern und das Bild ansehen, inkl. Schritt zu FR-011 von Hand; Ergebnis in `specs/032-ueber-fenster/research.md` als Nachtrag festhalten
- [X] T015 `docs/OFFENE_PUNKTE.md`: Punkt „„Über“-Fenster erstellen“ abhaken mit Kurzbeschreibung; beim Punkt zum GitHub-Actions-Workflow vermerken, dass die Release-Pakete den Lizenzhinweis für Python, die Drittbestandteile von Qt und weitere mitgelieferte Bibliotheken ergänzen müssen (spec.md Out of Scope); `docs/SPEC_ABDECKUNG.md` um Spec 032 ergänzen
- [X] T016 Prüfen, dass `git diff --stat src/cmd_partitionscout/analysis_log/ tests/test_analysis_log.py tests/snapshots/` leer ist (FR-008), dann in `specs/032-ueber-fenster/spec.md` den Status auf „Implemented“ setzen

## Dependencies & Execution Order

- Phase 1 (T001, T002) vor allem anderen: US2 braucht die Paketdaten, T002 die Neuinstallation.
- US1 (T003–T008): Tests T003–T005 parallel; dann T006 → T007 → T008 (der Dialog nutzt `about_info`, das Menü den Dialog).
- US2 (T009–T012) nach US1: T009 und T010 parallel; T011 → T012 (`about_dialog.py` ist dieselbe Datei wie in T007).
- Phase 5 nach beiden Stories; T013 vor T014–T016.

## Parallel Execution Examples

```text
US1: T003 (tests/test_about_info.py), T004 (tests/test_about_dialog.py), T005 (tests/test_main_window.py) gleichzeitig schreiben
US2: T009 (tests/test_about_info.py), T010 (tests/test_about_dialog.py) gleichzeitig schreiben
```

## Implementation Strategy

- **MVP**: Phase 1 + US1. Danach gibt es das Menü „Hilfe“, die Version und die technischen Angaben für Fehlermeldungen.
- **Danach**: US2 liefert die Lizenzhinweise, die erst für die Release-Pakete zwingend sind.
- Nach jedem Checkpoint läuft `python -m tools.check`.
