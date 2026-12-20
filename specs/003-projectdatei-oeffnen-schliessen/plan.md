# Implementation Plan: Projektdatei öffnen und schließen

**Branch**: `003-projectdatei-oeffnen-schliessen` | **Date**: 2026-12-09 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/003-projectdatei-oeffnen-schliessen/spec.md`

## Summary

Das Feature ergänzt die bestehende Qt-Menüaktion `Datei > Öffnen` um eine native `.dhd`-Dateiauswahl und die Aktion `Datei > Schließen` um das Freigeben des aktuellen Projektzustands. Eine Dateiverwaltungsklasse hält höchstens eine offene Projektdatei und delegiert die Betriebssystem-Sperre an ein plattformabhängiges Lock-Backend. Die UI aktualisiert ausschließlich die Titelleiste und führt keinen Dateiinhaltszugriff aus.

## Technical Context

**Language/Version**: Python 3.10 oder neuer

**Primary Dependencies**: PySide6; Python-Standardbibliothek für Dateipfade und Betriebssystemzugriff

**Storage**: Keine Persistenz; der offene Projektzustand existiert nur zur Laufzeit

**Testing**: pytest mit Qt-offscreen-Backend und isolierten temporären Dateien

**Target Platform**: Linux aktuell; Windows-Support als austauschbares Lock-Backend vorbereitet

**Project Type**: Desktop-Anwendung

**Performance Goals**: Auswahl, Sperre und Titelleistenaktualisierung erfolgen synchron ohne sichtbare Verzögerung

**Constraints**: Keine Inhaltsverarbeitung oder Validierung; ausschließlich `.dhd` auswählbar; höchstens eine geöffnete Datei

**Scale/Scope**: Bestehendes `MainWindow`, eine Projektdateiverwaltungsabstraktion, ein plattformabhängiges Lock-Backend und zusätzliche Tests

## Constitution Check

Die Projektverfassung enthält ausschließlich Platzhalter und definiert keine verbindlichen weiteren Regeln.

**Vor dem Entwurf:** PASS

- Keine neue UI-Framework-Abhängigkeit
- Keine Persistenz oder Inhaltsverarbeitung
- Bestehende Hauptfensterstruktur bleibt erhalten
- Sperrmechanismus bleibt hinter einer klaren Schnittstelle

**Nach dem Entwurf:** PASS

- Dateiauswahl wird ausschließlich über native Qt-Widgets geplant
- Datenmodell bleibt transient und klein
- Linux- und Windows-Backend können getrennt getestet werden
- Fehlerfälle werden ohne Platzhalterdialoge behandelt

## Project Structure

### Documentation (this feature)

```text
specs/003-projectdatei-oeffnen-schliessen/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    ├── project-file-ui.md
    └── file-lock.md
```

### Source Code (repository root)

```text
src/cmd_partitionscout/
├── app.py
├── main_window.py
├── project_file.py
└── file_lock.py

tests/
├── test_main_window.py
└── test_project_file.py
```

**Structure Decision**: Die bestehende `MainWindow`-Klasse übernimmt nur Qt-/UI-Interaktion. Eine `ProjectFileManager`-Klasse verwaltet den Laufzeitzustand genau einer Datei. Eine `FileLock`-Schnittstelle kapselt das Betriebssystem; Linux erhält eine Implementierung auf Dateideskriptor-/Record-Locking-Basis, Windows wird als separater Adapter vorbereitet.

## Architecture

- `MainWindow`: zeigt `Datei > Öffnen` und `Datei > Schließen`, öffnet die native Dateiwahl und aktualisiert die Titelleiste.
- `ProjectFileManager`: prüft `.dhd`, löst erfolgreich ausgewählte Pfade auf, sperrt die neue Datei, löst vorherige Sperren kontrolliert und verwaltet den geschlossenen Zustand.
- `FileLockBackend`: kapselt Plattformdetails und stellt ausschließlich `acquire(path)` sowie `release()` bereit.
- Keine Klasse liest oder interpretiert Dateiinhalte.

## State Transitions

1. `Kein Projekt geöffnet` -> erfolgreiche `.dhd`-Auswahl -> Lock erworben -> `Projekt geöffnet`.
2. `Projekt geöffnet` -> erfolgreiche neue Auswahl -> vorheriges Lock freigeben -> neues Lock erwerben -> Titel aktualisieren.
3. `Projekt geöffnet` -> Schließen -> Lock freigeben -> Titel zurücksetzen -> `Kein Projekt geöffnet`.
4. Abbruch oder Lock-/Pfadfehler -> alter Zustand unverändert.

## Error Strategy

- Abbruch der Dateiauswahl: kein Zustandwechsel und keine Meldung.
- Datei bereits gesperrt: neue Datei nicht als geöffnet behandeln; bestehende Sperre/Titelleiste unverändert.
- Datei nicht mehr vorhanden: vor Lock-Erwerb prüfen, Zustand unverändert.
- Datei nicht öffnbar: Lock-Erwerb scheitert, Zustand unverändert.

## Test Strategy

- UI-Tests prüfen Menüverbindungen, Dateifilter und Titelleistenaktualisierung.
- Dateiverwaltungstests prüfen Öffnen, Schließen, Wechsel zwischen Dateien und Abbruch.
- Lock-Tests prüfen reale Sperre auf Linux und simulierte Sperrkonflikte in isolierten temporären Dateien.
- Regressionstests prüfen bestehendes Fensterverhalten und die alten Menü-/Fensterfunktionen.

## Complexity Tracking

Keine Verfassungsverletzungen. Zusätzliche Klassen sind erforderlich, um UI, Dateizustand und Betriebssystem-Locking sauber zu trennen.
