# Data Model: CMD-HD-Partitions-Tabelle

## Overview

Die Tabellenansicht besitzt kein eigenes Datenmodell für Partitionswerte. Sie bildet die bestehende Laufzeitliste `PartitionTableResult.partitions` ab.

## Read Model

### PartitionRowView

- `partition_id`: bestehende stabile Laufzeit-ID.
- `order`: ursprüngliche Einlesereihenfolge.
- `partition_name`: anzuzeigender Name.
- `partition_type_name`: anzuzeigender Partitionstyp.
- `start_display`: lesbare Darstellung der Startposition.
- `size_display`: lesbare Darstellung der Größe.
- `system_label`: `Ja - System` oder `Nein`.

## Mapping Rules

- Eine gültige Partition erzeugt genau eine Tabellenzeile.
- Reihenfolge wird durch `PartitionEntry.order` bestimmt.
- Keine Sortierung oder Gruppierung darf nachträglich angewendet werden.
- Eine leere oder ungültige Partitionstabelle erzeugt null Zeilen.
- Die Zeile enthält keine Rohdaten und verändert keine Partitionsdaten.

## System Marking

- `is_system_partition=True` wird als `Ja - System` angezeigt.
- Andere Einträge werden als `Nein` angezeigt.
- Die Kennzeichnung basiert auf einem Textfeld, nicht ausschließlich auf Farbe.

## Future ID Use

- `partition_id` bleibt als nicht-bearbeitbarer Tabellenwert sichtbar.
- Die ID wird intern jeder Zeile zugeordnet.
- Zukünftige Mehrfachselektion kann die ID als stabilen Key verwenden.
