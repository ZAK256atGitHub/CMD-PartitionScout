# Data Model: CMD-HD-Partitionstabelle

## Overview

Partitionen werden als geordnete, laufzeitstabile Datenobjekte gespeichert. Es erfolgt keine Persistenz und keine UI-Repräsentation.

## Entities

### PartitionTableLocation

- `cmd_hd_start_bytes`: absoluter Start der gefundenen CMD-HD-Struktur.
- `table_sector_offset`: `$E6-$E7` als Anzahl von CMD-Sektoren.
- `table_byte_offset`: absolute Byteposition des ersten Tabellen-Sektors.

### PartitionTableSector

- `byte_offset`: absoluter Byteoffset in der DHD-Datei.
- `raw_data`: genau 256 Byte.
- `next_track`: erstes Verkettungsbyte.
- `next_sector`: zweites Verkettungsbyte.

### PartitionEntry

- `partition_id`: stabile Laufzeit-ID, unabhängig von allen anderen Feldern.
- `order`: ursprüngliche Reihenfolge in der rekonstruierten Tabelle.
- `is_system_partition`: `True` nur für Partition 0 mit Typ `0xFF`, die bei `X*$200` beginnt.
- `partition_number`: Tabellenplatz `Sektor * 8 + Platz`; bleibt nach gelöschten Einträgen unverändert.
- `partition_type`: dokumentierter Partitionstypwert.
- `partition_name`: PETASCII-basierter Name.
- `start_scsi_blocks`: Start in 512-Byte-SCSI-Blöcken.
- `size_scsi_blocks`: Größe in 512-Byte-SCSI-Blöcken.
- `raw_data`: exakt 32 unveränderte Eintragsbytes.

### PartitionTableResult

- `location`: `PartitionTableLocation` oder `None`.
- `sectors`: eingelesene vollständige Tabellen-Sektoren.
- `partitions`: geordnete gültige Partitionseinträge.
- `status`: Erfolg oder Fehlerursache.

## Validation Rules

- Jede Partition-ID muss innerhalb des Laufzeitdatensatzes eindeutig sein.
- `order` bildet die ursprüngliche Einlesereihenfolge ab.
- `start_scsi_blocks` und `size_scsi_blocks` müssen nicht negativ sein.
- `raw_data` muss genau 32 Byte enthalten.
- Partitionsdaten dürfen nicht außerhalb der DHD-Datei liegen.
- Bei globalem Tabellenfehler darf `partitions` nicht als erfolgreiches Teilresultat gespeichert werden.

## State Transitions

- Kein CMD-HD-Treffer -> keine Partitionsposition und kein Tabellenzustand.
- CMD-HD-Treffer -> Tabelle suchen.
- Gültige Tabelle -> geordnete Partitionen speichern.
- Ungültiger globaler Tabellenfehler -> Status Fehler und keine Partitionenliste.
- Ungültiger einzelner Eintrag -> Eintrag verwerfen, Tabellenlesung fortsetzen.
- Datei geschlossen -> Tabelle und IDs können verworfen werden.
