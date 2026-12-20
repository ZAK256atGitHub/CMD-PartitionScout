# Implementation Plan: CMD-HD-Partitions-Tabelle

**Branch**: `008-partitions-tabellenansicht` | **Date**: 2026-12-09 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/008-partitions-tabellenansicht/spec.md`

## Summary

Die bestehende Hauptfensterstruktur erhält oberhalb der grafischen Datenträgerdarstellung eine read-only Qt-Tabelle. Die Tabelle erhält ihre Zeilen ausschließlich aus der vorhandenen `PartitionTableResult`-Laufzeitstruktur. Sie zeigt Partitions-ID, Name, Typ, Startposition, Größe und Systemkennzeichnung in unveränderter Einlesereihenfolge. Auswahl-, Sortier-, Filter-, Mutations- und Synchronisationslogik werden nicht implementiert.

## Technical Context

**Language/Version**: Python 3.10 oder neuer

**Primary Dependencies**: PySide6; bestehende `PartitionTableResult`-, `VirtualDisk`- und `DiskView`-Klassen

**Storage**: Keine neue Persistenz; Tabelle bildet ausschließlich vorhandene Laufzeitdaten ab

**Testing**: pytest mit Qt-offscreen-Backend

**Target Platform**: Qt-fähige Desktop-Plattformen

**Project Type**: Desktop-Anwendung

**Performance Goals**: Direkte zeilenweise Aktualisierung beim Öffnen und Schließen

**Constraints**: Read-only, keine Auswahl, keine Sortierung, keine Dateianalyse und kein UI-datenseitiges Schreiben

**Scale/Scope**: Ein neuer Tabellenwidget, bestehendes Hauptfenster, bestehende Partitionsergebnisdaten

## Constitution Check

Die Projektverfassung enthält ausschließlich Platzhalter und legt keine verbindlichen Regeln fest.

**Vor dem Entwurf:** PASS

- Keine DHD- oder Partitionstabellenanalyse in der Tabelle
- Keine Auswahl-/Bearbeitungsfunktionen
- Bestehende Datenträgerdarstellung bleibt erhalten
- Keine neue Datenpersistenz

**Nach dem Entwurf:** PASS

- Datenmodell und Qt-Ansicht bleiben getrennt
- Zeilen zeigen ausschließlich gültige Partitionseinträge
- Interne Reihenfolge und ID bleiben unverändert
- Systemkennzeichnung ist sichtbar und nicht farbabhängig

## Project Structure

### Documentation (this feature)

```text
specs/008-partitions-tabellenansicht/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    ├── partition-table-view.md
    └── partition-row.md
```

### Source Code (repository root)

```text
src/cmd_partitionscout/
├── main_window.py
├── disk_view.py
├── disk_model.py
├── partition_model.py
└── partition_table_view.py

tests/
├── test_main_window.py
└── test_partition_table_view.py
```

**Structure Decision**: Eine `PartitionTableView` kapselt eine read-only Qt-Tabelle oberhalb des bestehenden zentralen Datenträger-Containers. `MainWindow` übergibt nur bereits eingelesene `PartitionTableResult`-Daten und leert die Tabelle beim Schließen.

## UI Components

- `PartitionTableView`: read-only Tabellencontainer mit festen sechs Spalten.
- `PartitionTableModel`: geordnete Datenansicht, die Zeilen aus vorhandenen `PartitionEntry`-Objekten übernimmt.
- `SystemPartitionMarker`: visuelles Kennzeichen in der letzten Spalte, unabhängig von Auswahl oder Farbe.

## Column Contract

1. `Partitions-ID`
2. `Name`
3. `Typ`
4. `Startposition`
5. `Größe`
6. `Systempartition`

Die Spaltenreihenfolge bleibt fest. Die Tabelle bietet keine sortierbaren Header-Aktionen und keine Bearbeitung.

## Update Flow

1. Nach erfolgreichem Einlesen wird `PartitionTableResult.partitions` bereitgestellt.
2. Die Tabelle setzt genau diese Einträge in ihrer vorhandenen Einlesereihenfolge.
3. Jede Zeile referenziert intern `partition_id`.
4. Beim Schließen werden alle Zeilen entfernt.
5. Bei fehlenden oder ungültigen Daten bleibt die Tabelle leer.

## System Marking

Die Systemspalte zeigt für Partition 0 eine nicht-farbabhängige Kennzeichnung wie `Ja / System` und für alle anderen Einträge `Nein`. Keine Zeilenauswahl oder Hervorhebung wird verwendet.

## Test Strategy

- Test für alle sechs Spalten und feste Spaltenreihenfolge.
- Test für Zeilenanzahl und unveränderte `order`-Reihenfolge.
- Test für Partitions-ID, Name, Typ, Start, Größe und Systemspalte.
- Test für identische Namen, eindeutige Zeilen über ID und keine automatische Sortierung.
- Test für leere, ungültige und gemischte Daten.
- Test für Open-Fill, Close-Clear und Wiederöffnung mit Ersatzdaten.
- Regressionstests für bestehende Datenträgeransicht, CMD-HD-Markierung und Fenstergröße.

## Complexity Tracking

Keine Verfassungsverletzungen. Die read-only Tabellenansicht ist nötig, um vorhandene interne Partitiondaten sichtbar zu machen, ohne Analyse-, Auswahl- oder Sortierlogik hinzuzufügen.
