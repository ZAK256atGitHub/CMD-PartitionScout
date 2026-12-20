# Implementation Plan: CMD-HD-Partitionstabelle einlesen

**Branch**: `007-cmd-hd-partition-table` | **Date**: 2026-12-09 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/007-cmd-hd-partition-table/spec.md`

## Summary

Nach erfolgreicher CMD-HD-Erkennung liest ein separater Partitionstabellenanalysator die Konfiguration bei der gefundenen CMD-HD-Startposition, bestimmt die Partitionstabelle aus dem MSB-Feld `$E6-$E7`, folgt verketteten 256-Byte-Sektoren und rekonstruiert gültige 32-Byte-Partitionseinträge. Die Daten werden mit stabilen Laufzeit-IDs, Reihenfolge, Systemkennzeichnung, Start-/Größenfeldern und unveränderten Rohbytes gespeichert. UI- und DHD-Dateiverwaltung bleiben unverändert.

## Technical Context

**Language/Version**: Python 3.10 oder neuer

**Primary Dependencies**: Python-Standardbibliothek; bestehende CMD-HD-Signatur- und Datenträgerklassen

**Storage**: Laufzeitliste gültiger Partitionseinträge; keine Persistenz oder UI-Anzeige

**Testing**: pytest mit temporären Binärdateien für Konfiguration, Verkettung und Partitionseinträge

**Target Platform**: Qt-fähige Desktop-Plattformen

**Project Type**: Desktop-Anwendung

**Performance Goals**: Ein einmaliger synchroner Einlesevorgang nach erfolgreichem CMD-HD-Suchtreffer

**Constraints**: Keine Partitionengrafik, keine Dateiinhaltsvalidierung außerhalb der Tabellenstruktur, keine Änderung der DHD-Datei

**Scale/Scope**: Ein neuer Partitionstabellenanalysator, ein Datenmodell mit stabilen IDs und neue Unit-/Integrations-Tests

## Constitution Check

Die Projektverfassung enthält ausschließlich Platzhalter und legt keine verbindlichen Regeln fest.

**Vor dem Entwurf:** PASS

- Keine UI- oder Dateiverwaltungsänderung
- Keine Persistenz außerhalb des Laufzeitmodells
- Keine Änderung bestehender CMD-HD-Signatur- oder Sperrlayouts
- Einheiten und Partitionseinträge bleiben getrennt

**Nach dem Entwurf:** PASS

- Partitionstabelle wird hinter einer eigenen Analyseklasse verarbeitet
- Stabiler ID-Generator ist vom GUI-Sortierungszustand entkoppelt
- Fehler erzeugen keine Teilpartitionenliste
- Zukunftskomponenten können die Datenstruktur wiederverwenden

## Project Structure

### Documentation (this feature)

```text
specs/007-cmd-hd-partition-table/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    ├── partition-table-analysis.md
    └── partition-data.md
```

### Source Code (repository root)

```text
src/cmd_partitionscout/
├── dhd_analysis.py
├── partition_table.py
├── partition_model.py
└── disk_model.py

tests/
├── test_dhd_analysis.py
└── test_partition_table.py
```

**Structure Decision**: Die Analyse wird in einem UI-unabhängigen `partition_table.py` implementiert. `partition_model.py` hält stabile Laufzeit-IDs und rohe Daten. `disk_model.py` kann optional eine geordnete Partitionstabellenreferenz aufnehmen, ohne bestehende Datenträgerdarstellung zu verändern.

## Unit Model

- **SCSI-Block**: 512 Byte.
- **CMD-Sektor**: 256 Byte.
- **Tabellensektor**: 256 Byte, mit Verkettungsbytes und acht 32-Byte-Einträgen.
- **Partitionsstart**: dokumentierte 24-Bit-/drei-Byte-Werte werden als SCSI-Blockanzahl interpretiert.
- **Partitionsgröße**: dokumentierte 16-Bit-/zwei-Byte-Werte werden als SCSI-Blöcke interpretiert.
- **Tabellenoffset aus `$E6-$E7`**: MSB kodierte CMD-Sektoranzahl, relativ zur CMD-HD-Struktur `X*$200`; Tabellenbyteoffset wird mit `X*$200 + sektor_offset*256` berechnet.

## Search and Chain Algorithm

1. Lese `$E6-$E7` aus dem Konfigurationsblock bei der bekannten CMD-HD-Startposition.
2. Dekodiere die MSB-kodierte CMD-Sektorposition.
3. Berechne den absoluten Tabellen-Sektoroffset in Bytes.
4. Lese genau 256 Bytes.
5. Lies die Verkettungsfelder der ersten zwei Bytes.
6. Verarbeite acht aufeinanderfolgende 32-Byte-Einträge.
7. Wenn das nächste Verknüpfungsfeld das dokumentierte Ende kennzeichnet, stoppe.
8. Wenn eine gültige Weiterverkettung existiert, berechne den nächsten Tabellen-Sektor und wiederhole.
9. Bei Schleife, Dateiende oder ungültigem Link stoppe mit Fehlerstatus und verwirf die gesamte noch nicht bestätigte Tabellenliste.

## Partition Entry Validation

Ein Eintrag gilt nur dann als gültig, wenn:

- der Eintrag vollständig 32 Byte enthält.
- der Partitionstyp einem dokumentierten Wert entspricht.
- Startposition und Größe in SCSI-Blöcken innerhalb der Datei liegen beziehungsweise plausibel begrenzt sind.
- Namebytes lesbar dekodiert werden können oder als PETASCII-Rohdaten erhalten bleiben, ohne den Eintrag fälschlich ungültig zu machen.
- kein unbekannter System-/Mehrfachkonflikt vorliegt.

Ungültige Einträge werden verworfen; der Einlesevorgang darf in anderen Fällen fortgesetzt werden, sofern die Tabellenverkettung weiterhin gültig ist.

## Partition ID Strategy

- Eine Laufzeit-ID wird pro gültigem Partitionseintrag beim erfolgreichen Einlesen erzeugt.
- Die ID wird nicht aus Name, Typ, Position, Größe oder GUI-Index abgeleitet.
- Die Reihenfolge wird separat in `order` gespeichert.
- Die ID bleibt stabil, solange der Datenträger bzw. die Partitionstabellenanalyse aktiv ist.
- Eine spätere Neuauflistung darf Reihenfolge verändern, aber keine bestehende ID neu zuordnen.

## Error Strategy

- Ungültige Tabellenposition: kein Ergebnis.
- Dateiende oder beschädigte Verkettung: kein erfolgreiches Ergebnis, bestehende CMD-HD-Daten bleiben erhalten.
- Schleifenverkettung: Abbruch ohne unendliche Wiederholung.
- Ungültiger Eintrag: Eintrag wird verworfen; weitere gültige Einträge dürfen weiterhin ausgewertet werden.
- Kein partielles Tabellen-Ergebnis darf an den Datenträger erfolgreich gespeichert werden.

## Test Strategy

- Tests für Tabellenposition aus `$E6-$E7` in CMD-Sektoren und Start in SCSI-Blöcken.
- Tests für verkettete 256-Byte-Sektoren, Endmarkierung und Schleifen.
- Tests für acht Einträge je Sektor und Reihenfolge über mehrere Sektoren.
- Tests für Typ, PETASCII-Name, Start/MSB und Größe/MSB.
- Tests für Systempartition 0.
- Tests für ungültige, teilweise, außerhalb liegende und beschädigte Einträge.
- Tests für eindeutige und stabile Partitions-IDs unabhängig von Reihenfolge.
- Regressionstests für Signatur, CMD-HD-Markierung, Fenstergöße und DHD-Open/Close.

## Complexity Tracking

Keine Verfassungsverletzungen. Die neue Analyseklasse und das Partitionsmodell sind nötig, um Einheiten, Verkettung und IDs sauber zu trennen.
