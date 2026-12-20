# Implementation Plan: DHD-Datenträgeransicht

**Branch**: `004-dhd-datentraegeransicht` | **Date**: 2026-12-09 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/004-dhd-datentraegeransicht/spec.md`

## Summary

Das Hauptfenster erhält einen zentralen Darstellungsbereich für geöffnete DHD-Dateien als virtuelle Datenträgerzeilen. Jede Zeile besteht aus einem linken Informationsbereich und einem rechten grafischen Platzhalterblock. Die Größe wird aus Dateimetadaten ermittelt, benutzerfreundlich formatiert und zusammen mit dem größten dargestellten Datenträger in eine proportionale Layoutbreite umgerechnet. Die Datenhaltung verwendet eine erweiterbare Datenträgerliste, während Qt-Komponenten nur Darstellung und Größenanpassung übernehmen.

## Technical Context

**Language/Version**: Python 3.10 oder neuer

**Primary Dependencies**: PySide6; Python-Standardbibliothek für Dateigrößen und Pfade

**Storage**: Laufzeitobjekte in einer Datenträgerliste; keine zusätzliche Persistenz

**Testing**: pytest mit Qt-offscreen-Backend und Größenberechnungs-Unit-Tests

**Target Platform**: Qt-fähige Desktop-Plattformen

**Project Type**: Desktop-Anwendung

**Performance Goals**: Neuberechnung und Neuzeichnung synchron bei Öffnen, Schließen und Fenstergrößenänderung

**Constraints**: Keine Partitionen, Volumes oder Dateiinhalte; genau ein Platzhalter pro sichtbarem Datenträger

**Scale/Scope**: Bestehendes Hauptfenster, eine neue Datenträgerliste, eine Layoutberechnung und neue Qt-Widgets

## Constitution Check

Die Projektverfassung enthält ausschließlich Platzhalter und legt keine verbindlichen weiteren Regeln fest.

**Vor dem Entwurf:** PASS

- Bestehende Hauptfensterstruktur bleibt erhalten
- Keine neue externe UI-Abhängigkeit
- Keine Inhaltsverarbeitung oder Persistenz
- Darstellung bleibt von Dateisperre getrennt

**Nach dem Entwurf:** PASS

- Datenmodell und Layoutberechnung werden getrennt
- UI-Komponenten bleiben wiederverwendbar
- Mehrere zukünftige Datenträger sind als Liste vorgesehen
- Platzhalter ist ohne Partitionen- oder Dateisystemkonzept aufgebaut

## Project Structure

### Documentation (this feature)

```text
specs/004-dhd-datentraegeransicht/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    ├── disk-view.md
    └── disk-layout.md
```

### Source Code (repository root)

```text
src/cmd_partitionscout/
├── app.py
├── main_window.py
├── project_file.py
├── file_lock.py
├── disk_model.py
├── disk_layout.py
└── disk_view.py

tests/
├── test_main_window.py
├── test_project_file.py
└── test_disk_view.py
```

**Structure Decision**: Die Darstellung wird in drei Schichten getrennt: `disk_model` verwaltet Datenträgerobjekte, `disk_layout` berechnet Proportionen und Größenformatierung, `disk_view` stellt Qt-Widgets und Fenstergrößenreaktionen bereit. `MainWindow` aktualisiert das Modell nur beim Öffnen und Schließen.

## UI Components

- `DiskView`: Scroll-/Container-Komponente für eine vertikale Liste von Datenträgerzeilen.
- `DiskRowWidget`: repräsentiert eine Datenträgerzeile mit linkem Informationsbereich und rechter Platzhalterfläche.
- `DiskPlaceholderWidget`: einfache grafische Fläche für den vollständigen Platzhalterblock.
- `DiskListModel`: hält eine erweiterbare geordnete Liste von Datenträgerobjekten.

## Scaling Rule

Die relative Platzhalterbreite eines Datenträgers wird berechnet als:

```text
relative_width = disk_size / maximum_disk_size
pixel_width = available_graphic_width * relative_width
```

Die größte Dateigröße erhält 100 Prozent; kleinere Datenträger erhalten einen proportionalen Anteil. Bei einer Dateigröße von 0 wird die Breite auf 0 begrenzt und keine negative oder unbestimmte Breite erzeugt.

## Update Flow

1. Erfolgreiches Öffnen liefert den Pfad und aktualisiert die Projektdateiverwaltung.
2. Die Darstellung liest die aktuelle Dateigröße über Dateimetadaten.
3. Das Datenträgerobjekt wird Nummer 0 und mit Platzhalter ergänzt.
4. Die Liste berechnet die größte Größe und aktualisiert alle Breiten.
5. Beim Schließen oder Ersetzen wird die Liste aktualisiert und die Anzeige geleert oder neu aufgebaut.
6. Bei Fenstergrößenänderung wird nur das Layout neu berechnet, ohne Dateiinhalte zu lesen.

## Test Strategy

- Unit-Tests prüfen Byte-, KB-, MB-, GB- und TB-Formatierung.
- Unit-Tests prüfen 100 Prozent für den größten Datenträger, proportionale kleinere Breiten und Nullgröße.
- Qt-Tests prüfen leere Darstellung, Datenträger 0, Platzhalteranzahl und Titelfreigabe.
- Qt-Resize-Tests prüfen relative Breiten bei unterschiedlichen Fenstergrößen.
- Erweiterungstests prüfen, dass eine Datenträgerliste mehrere Objekte aufnehmen und untereinander anzeigen kann.
- Bestehende Öffnen-/Schließen-Tests werden als Regression ausgeführt.

## Complexity Tracking

Keine Verfassungsverletzungen. Die neuen Klassen sind nötig, um Daten, Layoutberechnung und Qt-Darstellung getrennt und testbar zu halten.
