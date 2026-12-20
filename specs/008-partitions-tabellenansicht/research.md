# Recherche: CMD-HD-Partitions-Tabelle

**Feature**: CMD-HD-Partitions-Tabelle

**Date**: 2026-12-09

## Decision 1: Read-only Qt-Tabelle

**Decision**: Die Anzeige verwendet eine read-only Qt-Tabelle oberhalb der Datenträgeransicht.

**Rationale**: Das Feature verlangt ausschließlich Anzeige und verbietet Bearbeitung, Auswahl und Sortierung.

**Alternatives considered**:

- Editable QTableWidget: verworfen, da Zellen bearbeitbar werden könnten.
- Custom Paint-Widget: verworfen, da Spalten, Header und Zeilenstruktur bereits von Qt-Tabellen bereitgestellt werden.

## Decision 2: Fixed column order

**Decision**: Die Spaltenreihenfolge ist fest: ID, Name, Typ, Startposition, Größe, Systempartition.

**Rationale**: Diese Reihenfolge entspricht der Spezifikation und verhindert eine automatische Sortierung oder Neuordnung.

**Alternatives considered**:

- Benutzerkonfigurierte Spaltenreihenfolge: verworfen, da Sortierung/Anordnung dieses Feature nicht enthält.

## Decision 3: Systempartition without selection

**Decision**: Die Systemspalte zeigt einen sichtbaren Text wie `Ja - System` statt nur einer Farbe.

**Rationale**: Die Kennzeichnung muss eindeutig sichtbar sein und darf nicht ausschließlich von Farbe abhängen.

**Alternatives considered**:

- Nur farbliche Hervorhebung: verworfen, da die Spezifikation eindeutige visuelle Kennzeichnung verlangt.

## Decision 4: Existing runtime partition data

**Decision**: Die Tabelle liest nur `PartitionTableResult.partitions` und startet keine Partitionstabellenanalyse.

**Rationale**: Datenanalyse und UI-Darstellung bleiben getrennt.

**Alternatives considered**:

- Neue Analyse beim Tabellenaufbau: verworfen, da das Feature keine DHD-Daten neu lesen oder analysieren darf.

## Decision 5: Future selection via partition ID

**Decision**: Jede Zeile referenziert intern die bestehende `partition_id`, ohne eine Auswahlfunktion anzubieten.

**Rationale**: Die Datenzeile kann später für Auswahl oder Synchronisation verwendet werden, ohne die aktuelle Ansicht mutierbar zu machen.

**Alternatives considered**:

- Zeilenposition als Auswahlkey: verworfen, da sich Ordnung oder Filter später ändern könnten.
