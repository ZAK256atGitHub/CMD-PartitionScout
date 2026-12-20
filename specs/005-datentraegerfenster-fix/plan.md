# Implementation Plan: Datenträgerfenster-Fix

**Branch**: `005-datentraegerfenster-fix` | **Date**: 2026-12-09 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/005-datentraegerfenster-fix/spec.md`

## Summary

Die Datenträgeransicht wird so korrigiert, dass Widgets und Platzhalter die Hauptfenstergröße nicht beeinflussen. Die vorhandene proportionale Größenberechnung bleibt erhalten, erhält jedoch eine harte Obergrenze am tatsächlichen verfügbaren Anzeigebereich. Der Fix begrenzt Size Policies, Mindest-/Maximalbreiten und Widget-Neuerstellung; Dateiverwaltung und Sperrmechanismus bleiben unverändert.

## Technical Context

**Language/Version**: Python 3.10 oder neuer

**Primary Dependencies**: PySide6; bestehende `DiskView`, `disk_layout`, `ProjectFileManager`

**Storage**: Keine Änderungen; Laufzeitdatenträgerliste bleibt unverändert

**Testing**: pytest mit Qt-offscreen-Backend, Fenstergrößenvergleichen und Widget-Geometrietests

**Target Platform**: Qt-Desktop, Linux und spätere Windows-Unterstützung

**Project Type**: Desktop-Anwendung

**Performance Goals**: Keine automatische Fenstergrößenänderung; Reaktion auf Resize ohne kumulative Zustandsänderung

**Constraints**: Keine Änderung von Design, Dateiverwaltung oder proportionale Verhältnislogik

**Scale/Scope**: Zwei UI-Dateien, eine Layoutfunktion, bestehende Tests

## Constitution Check

Die Projektverfassung enthält ausschließlich Platzhalter und legt keine verbindlichen Regeln fest.

**Vor dem Entwurf:** PASS

- Bestehende UI bleibt visuell unverändert
- Kein Eingriff in Dateiverwaltung oder Sperren
- Bestehende proportionale Berechnung bleibt die Grundlage
- Änderung bleibt auf Layoutbegrenzung beschränkt

**Nach dem Entwurf:** PASS

- Ursache und UI-Hints werden getrennt geprüft
- Keine neuen Features oder Datenentitäten
- Fenstergröße bleibt ein Außerhalb-Faktor des Datenträgerlayouts
- Mehrfachdarstellung bleibt durch bestehende Liste erhalten

## Project Structure

### Documentation (this feature)

```text
specs/005-datentraegerfenster-fix/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    ├── window-layout.md
    └── disk-layout-boundary.md
```

### Source Code (repository root)

```text
src/cmd_partitionscout/
├── main_window.py
├── disk_view.py
└── disk_layout.py

tests/
├── test_main_window.py
└── test_disk_view.py
```

**Structure Decision**: Die Korrektur bleibt in `DiskView` und `disk_layout`. `MainWindow` und Dateiverwaltung erhalten keine Änderung. Bestehende Datenträgerdaten und die proportionale Formel bleiben unverändert.

## Technical Analysis

### Verdacht 1: Fixed-width Platzhalter

`DiskPlaceholderWidget.setFixedWidth(...)` setzt eine feste Größe, deren Größe-Hint vom Qt-Layout übernommen werden kann. Der Platzhalter darf stattdessen nur eine aktuelle Geometrie erhalten und darf keinen festen Größenhinweis außerhalb des verfügbaren Bereichs erzeugen.

### Verdacht 2: Mindestbreiten der Datenträgerzeile

`DiskRowWidget` erzwingt eine feste Informationsbreite von 220 Pixel plus Platzhalter mit einem Mindestwert von 20 und Außenabständen. Bei kleinen Fenstern kann die Summe größer als der verfügbare Inhalt sein.

### Verdacht 3: Layout-Hinweise nach Widget-Neuerstellung

`_rebuild()` entfernt und erstellt Datenträgerzeilen erneut. Wenn die neue Zeilenstruktur eine größere `sizeHint` oder `minimumSizeHint` liefert, kann Qt beim nächsten Layout-/Resize-Ereignis die Hauptfenstergröße beeinflussen.

### Verdacht 4: Berechnungsbreite ohne echte maximale Begrenzung

Die Berechnung verwendet `self.width() - 270`, berücksichtigt aber keine harte Obergrenze oder Minimum-/Maximum-Funktion des Platzhalters. Sehr große Prozentwerte können zusätzlich durch Qt-MinimumHints verstärkt werden.

## Planned Correction

1. Platzhalter darf keine feste Größe als Layoutanspruch setzen; nur tatsächliche Geometrie mit begrenztem Maximum wird verwendet.
2. Informationsbereich und Platzhalter erhalten eine gemeinsame verfügbare Breite statt unabhängiger Mindestansprüche.
3. `calculate_pixel_width` begrenzt `proportional_width` zusätzlich auf `available_width` und macht die Mindestbreite optional/innen begrenzt.
4. `DiskView` reduziert die berechnete Breite auf genau den Platz zwischen linkem Informationsbereich und Containerkante.
5. `MainWindow` wird nicht durch Datenträgergröße verändert oder neu angepasst.
6. Die proportionale Verhältnislogik bleibt unverändert: größte Datei 100 %, kleinere Datei relativ dazu.

## Resize and Open/Close Behavior

- Öffnen: bestehende Fenstergröße erfassen; Datenträgerwidgets neu aufbauen; keinen `resize`, `adjustSize` oder Layout-Size-Propagation-Aufruf ausführen.
- Schließen: Datenträgerzeile entfernen; Fenstergröße unverändert lassen.
- Mehrfaches Öffnen/Schließen: keine kumulative Mindestgröße oder Widgetanzahl in den Layout-Hint aufnehmen.
- Manuelles Fenster-Resize: `_recalculate_widths()` nur Geometrie aktualisieren; keine Fenstergrößenfunktion aufrufen.

## Test Strategy

- Vorher-/Nachher-Test der Fenstergröße beim Öffnen.
- Vorher-/Nachher-Test beim Schließen.
- 10 wiederholte Öffnen-/Schließen-Zyklen.
- Sehr kleine und sehr große Dateien mit begrenzter Platzhaltergeometrie.
- Zwei Fensterbreiten und Vergleich proportionaler relativer Breiten.
- Prüfung von `sizeHint`, `minimumSizeHint` und `maximumWidth` der Platzhalterwidgets.
- Bestehende Datenträger-, Sperr- und Hauptfensterregressionen erneut ausführen.

## Complexity Tracking

Keine Verfassungsverletzungen. Die Änderung beschränkt sich auf Layoutbegrenzung und Widgetgrößenanpassung.
