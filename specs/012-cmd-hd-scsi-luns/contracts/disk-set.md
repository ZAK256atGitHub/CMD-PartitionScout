# Contract: `cmd_partitionscout.disk_set` (Qt-frei)

## `find_lun_files(dhd_path) -> tuple[LunFile, ...]`

- Liefert die `.dhd` als erstes Element (ID 0, LUN 0) und danach alle vorhandenen Dateien `<stem>.<S><ID><LUN>` in ID/LUN-Reihenfolge, ID 0–6, LUN 0–7, ohne (0,0).
- `<S>` = `"S"` wenn das erste Zeichen der Endung von `dhd_path` ein `"D"` ist, sonst `"s"`; die restlichen Zeichen exakt (VICE).
- Nur reguläre Dateien; keine Inhalte werden gelesen.

## `read_drive_map(path, cmd_hd_start_bytes) -> tuple[DriveMapEntry, ...] | None`

- Liest 256 Byte ab `cmd_hd_start_bytes + 0x500`; `None` bei zu kurzer Datei oder Lesefehler.
- Ergebnis in Slot-Reihenfolge, gefiltert nach den Regeln aus data-model.md.

## `build_disk_layouts(lun_files, drive_map, partitions=()) -> tuple[DiskLayout, ...]`

1. Datenträger = Vereinigung aus Dateien und Tabelleneinträgen, sortiert nach (ID, LUN); (0,0) immer zuerst.
2. Tabelleneinträge: `start_block` aus der Tabelle; Datei fehlt → `path=None`, Hinweis `FILE_MISSING`.
3. `owned_end_block` = kleinster Start eines anderen Datenträgers > eigener Start (Tabelle und angehängte); sonst None.
4. Nicht eingetragene Dateien (bzw. alle, wenn `drive_map` None/leer): in ID/LUN-Reihenfolge ab `max(Ende aller bisherigen)`; Ende = `start + max(file_blocks, range)`; Hinweis `NOT_IN_MAP` (nicht für (0,0)). Ohne Tabelle oder ohne Tabelleneintrag für (0,0) beginnt die `.dhd` bei Block 0, ohne Hinweis.
5. `display_blocks` gemäß data-model.md; Datei länger als Bereich → `OVERLAPS_NEXT`; Größe % 512 ≠ 0 → `NOT_512_ALIGNED`.
6. Fehlerhafte Einträge führen nie zu Ausnahmen.

## `split_partitions(layouts, partitions) -> dict[int, tuple[PartitionPart, ...]]`

- Schneidet jede Partition `[start, start+size)` mit den Bereichen der Datenträger; leere Schnitte entfallen.
- `part_number`/`part_count` in Reihenfolge der globalen Starts.

## `build_disk_segments(layout, disk_index, parts) -> tuple[DiskSegment, ...]`

- Lückenlose Abschnitte über `[0, display_blocks)`, in lokaler Reihenfolge, überlappungsfrei (überlappende Einträge wie bisher auf das Ende des Vorgängers geklemmt).
- Freie Bereiche in `[0, min(file_blocks, range))` → `FREE_KIND`; freie Bereiche ab `file_blocks` → `MISSING_KIND`; Bereich `[range, file_blocks)` bei Überhang → `OVERLAP_KIND` (keine Partitionen darin).
- Partitionsteil mit Ende > `file_blocks` → `missing_from_blocks = max(local_start, file_blocks)`, `truncated=True`.

## `available_end_blocks(layouts) -> int`

- `max(start_block + file_blocks)` über vorhandene Dateien; für `read_partition_table(..., available_end_bytes=…)`.

## `volume_info(parts_by_disk) -> dict[int, tuple[int, bool]]`

- `partition_id → (Index des ersten Datenträgers, part_count > 1)`.
