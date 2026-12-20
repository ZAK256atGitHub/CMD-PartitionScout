# Implementation Plan: CMD-HD-Signatur in DHD-Dateien erkennen

**Branch**: `006-cmd-hd-signatur` | **Date**: 2026-12-09 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/006-cmd-hd-signatur/spec.md`

## Summary

Nach erfolgreichem Öffnen einer DHD-Datei analysiert ein separater DHD-Analysator die Datei byteweise nach dem dokumentierten CMD-HD-ROM-Verfahren. Die Suche beginnt bei `X=0`, prüft für jeden Kandidaten 16 Signaturbytes am berechneten Konfigurationsblock und erhöht `X` andernfalls um 128 Blöcke. Bei einem Treffer wird der absolute Byteoffset in den Datenträgermodellen gespeichert. Die bestehende Qt-Platzhalterzeile erhält eine rote Linienüberlagerung, deren Position relativ zur gesamten DHD-Dateigröße neu berechnet wird.

## Technical Context

**Language/Version**: Python 3.10 oder neuer

**Primary Dependencies**: PySide6; Python-Standardbibliothek für Binärdateizugriff und Dateimetadaten

**Storage**: Laufzeitwert für absoluten CMD-HD-Byteoffset und relativen Anteil auf dem Datenträgerobjekt

**Testing**: pytest für Binärsuche und Linienproportion; Qt-offscreen für Platzhalter-/Linienanzeige und Resize

**Target Platform**: Qt-fähige Desktop-Plattformen

**Project Type**: Desktop-Anwendung

**Performance Goals**: Suche erfolgt synchron beim Öffnen; Kandidatenabstand 128 × 512 Byte

**Constraints**: Keine alternative lineare Signatursuche, keine Partitionen oder Dateiinhalteinterpretation

**Scale/Scope**: Bestehendes Dateiauswahl-/Sperrverhalten, DHD-Analysator, Datenträgermodell-Erweiterung und Platzhalterüberlagerung

## Constitution Check

Die Projektverfassung enthält ausschließlich Platzhalter und legt keine verbindlichen Regeln fest.

**Vor dem Entwurf:** PASS

- Bestehende Dateiverwaltung wird nicht verändert
- Bestehende Sperre wird weiterverwendet
- Datenträgerdarstellung wird nur um eine Überlagerung erweitert
- Keine Partitionen- oder Dateisysteminterpretation

**Nach dem Entwurf:** PASS

- DHD-Analyse ist von Qt-Darstellung getrennt
- Gefundener Offset wird im Datenträgermodell gespeichert
- Linie wird rein geometrisch aus Größe und Offset berechnet
- Fehler führen zu keinem Treffer und keiner Linie

## Project Structure

### Documentation (this feature)

```text
specs/006-cmd-hd-signatur/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    ├── dhd-analysis.md
    └── cmd-hd-marker.md
```

### Source Code (repository root)

```text
src/cmd_partitionscout/
├── main_window.py
├── project_file.py
├── disk_model.py
├── disk_view.py
└── dhd_analysis.py

tests/
├── test_project_file.py
├── test_disk_view.py
└── test_dhd_analysis.py
```

**Structure Decision**: `dhd_analysis.py` besitzt ausschließlich binäre CMD-HD-Suche. `disk_model.py` speichert den gefundenen Offset und den relativen Anteil. `disk_view.py` zeichnet aus diesen Daten eine rote Überlagerung in den Platzhalter. `main_window.py` startet die Analyse nach erfolgreichem Öffnen und setzt sie beim Schließen zurück.

## ROM Search Algorithm

Der DHD-Analysator verwendet ausschließlich folgende Sequenz:

1. Setze `X = 0`.
2. Berechne die Signaturadresse als `X * 512 + 0x500 + 0xF0` in Bytes (`0x5F0` für `X = 0`).
3. Prüfe exakt 16 aufeinanderfolgende Bytes gegen die CMD-HD-Signatur.
4. Bei Übereinstimmung speichere den absoluten Signaturbyteoffset und beende die Suche.
5. Bei Nichtübereinstimmung erhöhe `X` um 128 Blöcke, also um `128 * 512` Byte.
6. Wiederhole bis Treffer oder Dateiende.

Die berechnete Startadresse pro Kandidat entspricht `X * 512 + 0x500 + 0xF0`. Dies folgt der Dokumentationsposition `(X*$200+$500)+$F0`; der Konfigurationsblock ist LBA `X+2` (Bytes `X*512+0x400` bis `X*512+0x5FF`).

## Marker Calculation

```text
relative_position = cmd_hd_offset / file_size_bytes
marker_pixel_x = round(graphic_width * relative_position)
marker_pixel_x = clamp(marker_pixel_x, 0, graphic_width)
```

Die Linie wird als Überlagerung in der rechten Platzhalterfläche gezeichnet und kann bei späteren mehreren Datenträgern pro Zeile wiederholt werden.

## Error Strategy

- Keine Signatur: kein Offset und keine Linie.
- Zu kleine Datei: Suchkandidaten außerhalb der Datei werden nicht geprüft.
- Beschädigte oder nicht lesbare Datei: kein Treffer und bestehende Darstellung bleibt erhalten.
- Dateiende: Suche endet ohne Linie.
- Schließen: Offset und Linie werden zurückgesetzt.

## Test Strategy

- Unit-Tests bauen temporäre Dateien mit Signatur bei `X=0`, späterem Kandidaten und Dateiende.
- Negative Tests verwenden falsche, teilweise vorhandene oder zu kleine Signaturen.
- Positions-Unit-Tests prüfen 25 %, 50 % und relative Marker-Pixel für mehrere Grafikbreiten.
- GUI-Tests prüfen rote Linie, keine Linie bei Fehler und Resize-Neuberechnung.
- Regressionstests prüfen bestehende Platzhalter-, Fenstergrößen- und Dateiöffnungsfunktionen.

## Complexity Tracking

Keine Verfassungsverletzungen. Die Analyseklassen sind nötig, um Byteermittlung und grafische Darstellung unabhängig testbar zu halten.
