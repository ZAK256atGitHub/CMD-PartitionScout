# Recherche: CMD-HD-Partitionstabelle

**Feature**: CMD-HD-Partitionstabelle einlesen

**Date**: 2026-12-09

## Decision 1: Partitionstabellenoffset aus $E6-$E7

**Decision**: Die Konfiguration liest die Partitionstabellenposition aus `$E6-$E7` als MSB kodierten Wert in CMD-Sektoren.

**Rationale**: Das Dokument bezeichnet den Wert ausdrücklich als Offset von `X*$200` in 256-Byte-Sektoren.

**Formula**:

```text
table_sector = (byte_e6 << 8) | byte_e7
table_byte_offset = cmd_hd_start_byte + table_sector * 256
```

## Decision 2: 256-Byte-Tabellensektoren

**Decision**: Jeder Tabellen-Sektor wird als genau 256 Bytes gelesen. Die ersten zwei Bytes enthalten den nächsten Track/Sektor, danach folgen acht 32-Byte-Einträge.

**Rationale**: Das entspricht der Dokumentationsstruktur und verhindert implizites Vermischen mit 512-Byte-SCSI-Blöcken.

**Alternatives considered**:

- Ein Tabellensektor als 512 Byte lesen: verworfen, da das Dokument eine 256-Byte-CMD-Sektoreinheit beschreibt.

## Decision 3: Verkettungsende

**Decision**: Die Verkettung endet, wenn der dokumentierte nächste Link nicht existiert oder das Track-Byte `0x00` gefolgt vom Sektorzeichen `0xFF` ist.

**Rationale**: Das Dokument beschreibt `00 FF` als letztes Sektor-Kennzeichen.

**Alternatives considered**:

- Automatische Folge bis Dateiende: verworfen, da das Schleifen- und Beschädigungsrisiko unkontrolliert wäre.

## Decision 4: Partitionsstart und -größe in SCSI-Blöcken

**Decision**: Die Felder bei `$15-$17` und `$1E-$1F` werden als drei- beziehungsweise zweibyte MSB-Werte in SCSI-Blöcken interpretiert.

**Rationale**: Das Dokument bezeichnet Start und Größe ausdrücklich als blockbasierte Werte.

**Alternatives considered**:

- Direkte 256-Byte-Interpretation: verworfen, da Start und Größe als SCSI-Blöcke beschrieben sind.

## Decision 5: Stable runtime partition IDs

**Decision**: Eine neue Partitions-ID wird pro gültigem Eintrag in Einlesereihenfolge erzeugt und separat von der Tabellenreihenfolge gespeichert.

**Rationale**: Die ID bleibt unabhängig von Name, Typ, Position, Größe und späterer Sortierung stabil.

**Alternatives considered**:

- Position als ID: verworfen, da Sortierung oder spätere Filter die Identität verändern könnten.
- Hash aus den Rohdaten: verworfen, da Änderungen oder gleiche Einträge zu Kollisionen führen könnten.

## Decision 6: Verkettung auf Spur 1, Partitionsnummer aus dem Tabellenplatz (Convergence)

**Decision**: Die Partitionstabelle ist eine Spur (Spur 1) mit 32 nullbasierten Sektoren ab der Tabellenposition. Ein Link `01 S` zeigt auf `Tabellenanfang + S * 256`; nur `00 FF` beendet die Kette, jeder andere Link ist ein Kettenfehler (`invalid_chain`). Die Partitionsnummer ist der Tabellenplatz `Sektor * 8 + Platz`. Nur der Eintrag auf Platz 0 mit Typ `0xFF`, der bei `X*$200` beginnt, ist die Systempartition; Typ `0xFF` auf anderen Plätzen wird verworfen. Einträge, deren Ende hinter dem Dateiende liegt, werden verworfen.

**Rationale**: `test_data/drive56.dhd` verkettet Sektor i mit `01 i+1` und Sektor 31 mit `00 FF`. Laut Formatdokumentation bleiben beim Löschen einer Partition alle anderen Einträge an ihrem Platz, und nur Partition 0 kann eine Systempartition sein. Präzisiert Decision 3.

**Alternatives considered**:

- `01 01` als Kettenende: verworfen, da dann nur die ersten acht Einträge gelesen werden.
- Nummerierung nach Anzahl gültiger Einträge: verworfen, da sich die Nummern nach einer gelöschten Partition verschieben.

## Decision 7: Warnung bei überlappenden Partitionen (Convergence)

**Decision**: Überlappen sich gültige Partitionen, wird eine Warnung über das Modul-Logging ausgegeben. Das Ergebnis, die Partitionen und der Status bleiben unverändert.

**Rationale**: Überlappungen deuten auf eine beschädigte Tabelle hin; die Warnung hilft bei der Diagnose, ohne Anzeige oder Daten zu verändern.

**Alternatives considered**:

- Überlappende Partitionen verwerfen: verworfen, da die Spezifikation dies nicht verlangt und Daten verloren gingen.
- Warnung entfernen: verworfen, da sie in der Convergence-Prüfung eine echte Überlappung korrekt gemeldet hat.
