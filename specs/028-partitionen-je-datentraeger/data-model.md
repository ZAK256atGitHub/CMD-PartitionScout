# Data Model: Lage der Partitionen je Datenträger prüfen

Alle Werte in 512-Byte-Blöcken; „global“ heißt im Blockraum der CMD HD.

## PlacementReason (neu, `disk_set.py`, unveränderlich)

| Feld | Typ | Bedeutung |
|---|---|---|
| `kind` | `str` | `behind_file_end` (a), `missing_disk` (b), `not_in_map` (c, Datenträger außerhalb der Tabelle), `behind_table_end` (c, hinter dem Ende der Tabelle), `behind_all_files` (d) |
| `block` | `int` | globaler Block, ab dem der Grund gilt (erste Stelle bei zusammengefassten Gründen) |
| `file_names` | `tuple[str, ...]` | betroffene Datei(en); leer bei `behind_table_end` und `behind_all_files` |

- `text` (Eigenschaft): Satz nach research.md R4.
- Regeln: Die Gründe einer Partition sind nach `block` sortiert. Benachbarte Gründe derselben Art werden zu einem zusammengefasst (`file_names` ohne Doppelte, in Reihenfolge).

## Partition placements (neu)

`partition_placements(layouts, parts_by_disk) -> dict[int, tuple[PlacementReason, ...]]`

- Schlüssel: `PartitionEntry.partition_id`. Nur Partitionen mit mindestens einem Grund stehen drin.
- Ableitung nach research.md R3 aus `build_disk_segments` (ohne `placements`) und `DiskLayout` (`missing`, `in_drive_map`, `owned_end_block`, Schlüssel 0/0).

## DiskSegment (geändert, `partition_layout.py`)

| Feld | Änderung |
|---|---|
| `placement_notes: tuple[str, ...] = ()` | neu: Sätze der Partition aus `partition_placements`, nur bei Partitionssegmenten und nur wenn `placements` übergeben wurde |
| `truncated` | zusätzlich wahr auf einem Datenträger außerhalb der Laufwerkstabelle (nicht 0/0) |

## Unverändert

- `PartitionEntry.extends_beyond_file_end`, `available_end_blocks` (research.md R6)
- `DiskLayout`, `DiskNote`, `PartitionPart`
