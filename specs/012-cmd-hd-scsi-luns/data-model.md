# Data Model: CMD-HD-Images mit weiteren SCSI-LUN-Dateien

Alle Blockangaben in 512-Byte-Blöcken. „Global“ = CMD-Blockraum, „lokal“ = ab Anfang des Datenträgers.

## LunFile (neu, `disk_set.py`, frozen)

| Feld | Typ | Bedeutung |
|------|-----|-----------|
| scsi_id | int | 0–6 |
| lun | int | 0–7 |
| path | Path | absoluter Pfad |
| size_bytes | int | Dateigröße |

`blocks` = ceil(size_bytes / 512). Die `.dhd` ist `LunFile(0, 0, …)`.

## DriveMapEntry (neu, frozen)

| Feld | Typ | Bedeutung |
|------|-----|-----------|
| scsi_id | int | aus Bits 7–4 |
| lun | int | aus Bits 3–0 |
| start_block | int | 24-Bit-Start (global) |

Validierung: Slots mit $FF übersprungen; ID > 6 oder LUN > 7 ignoriert; doppelte ID/LUN → erster Eintrag gilt.

## DiskNote (neu, frozen)

`short` (Kurztext in der Zeile, ohne „⚠“) und `detail` (Tooltip). Arten: `NOT_IN_MAP`, `FILE_MISSING`, `OVERLAPS_NEXT`, `NOT_512_ALIGNED`.

## DiskLayout (neu, frozen) – ein Datenträger vor dem Zeichnen

| Feld | Typ | Bedeutung |
|------|-----|-----------|
| scsi_id, lun | int | |
| file_name | str | tatsächlicher bzw. erwarteter Dateiname |
| path | Path \| None | None = Datei fehlt |
| file_blocks | int | 0 bei fehlender Datei |
| file_size_bytes | int | |
| start_block | int | global |
| owned_end_block | int \| None | global; Ende des eigenen Bereichs (nächster Start), None = letzter |
| display_blocks | int | angezeigte Länge (lokal) |
| in_drive_map | bool | |
| notes | tuple[DiskNote, ...] | |

Regeln:
- Bereich laut Tabelle `range = owned_end_block − start_block` (falls bekannt).
- `display_blocks = max(file_blocks, range)` wenn `owned_end_block` bekannt; sonst `max(file_blocks, partitions_end − start_block)` (letzter Datenträger, ggf. 0).
- Zuordnung von Partitionen: über `[start_block, owned_end_block)` (letzter: bis ∞). Liegt eine Datei weiter als ihr Bereich, gehört der Überhang für Partitionen dem nächsten Datenträger.

## PartitionPart (neu, frozen)

| Feld | Typ | Bedeutung |
|------|-----|-----------|
| partition | PartitionEntry | |
| disk_index | int | Zeilennummer |
| local_start, size_blocks | int | lokal |
| part_number, part_count | int | „Teil x/n“; n = 1 → kein Zusatz |

## DiskSegment (erweitert, `partition_layout.py`)

Neue Felder: `disk_index: int = 0`, `part_number: int = 1`, `part_count: int = 1`, `missing_from_blocks: int | None = None` (lokal; ab hier rot überlagert), `disk_numbers: tuple[int, ...] = ()` (betroffene Datenträger für den Tooltip).

Neue Arten: `MISSING_KIND = "missing"` („Nicht vorhanden“), `OVERLAP_KIND = "overlap"` („Überlappt“).

Keys: Partition `("partition", partition_id)` (gleich in allen Zeilen → gemeinsame Auswahl); alle anderen `(kind, disk_index, start_blocks)`.

`truncated` (⚠) = Partitionsteil enthält einen „Nicht vorhanden“-Anteil oder `partition.extends_beyond_file_end`.

## PartitionEntry.extends_beyond_file_end (geändert)

Bezug: Ende des verfügbaren Blockraums = max(start_block + file_blocks) aller vorhandenen Dateien (Parameter `available_end_bytes` von `read_partition_table`, Standard = Dateigröße der `.dhd`).

## VirtualDisk (erweitert, `disk_model.py`)

Neue Felder: `scsi_id=0`, `lun=0`, `file_name=""`, `missing=False`, `display_size_bytes: int | None = None` (None → `size_bytes`), `notes=()`, `segments: tuple | None = None` (None → bisherige Berechnung aus `partition_table_result`). `DiskList.maximum_size_bytes` nutzt die angezeigte Größe.

## Volume-Info (Tabelle)

Mapping `partition_id → (disk_index, is_spanned)` für „Volume“ = `Datenträger {disk_index} Partition {partition_number}`, „Layout“ = „Übergreifend“ wenn `is_spanned`, sonst „Einfach“. Ohne Mapping: Datenträger 0, „Einfach“.

## Zustände beim Öffnen

`Auswahl → Suche LUN-Dateien → Sperren (alle oder keine) → Analyse (.dhd) → Datenträgerliste → Anzeige`. Fehler beim Sperren → Rollback, Meldung mit Dateiname, vorheriger Zustand bleibt.
