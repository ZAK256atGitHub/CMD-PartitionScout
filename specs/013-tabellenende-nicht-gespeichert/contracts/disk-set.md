# Contract: Änderungen an `disk_set` und `partition_layout` (013)

Ergänzt [012 contracts/disk-set.md](../../012-cmd-hd-scsi-luns/contracts/disk-set.md).

## `read_drive_map(path, cmd_hd_start_bytes) -> DriveMap | None`

- Liest `0x100` Byte ab `X·$200 + $500`; nicht lesbar → `None`.
- Slots 0–55 in Reihenfolge (Geräte nur 0–54): `$FF` → Ende; Startadresse dieses Slots = `end_block` (sofern brauchbar, R2).
- Kein `$FF` in den Slots 0–55 → `has_end_marker = False`, `end_block = None`.
- Ungültige/doppelte Einträge vor dem Ende werden übersprungen.

## `build_disk_layouts(lun_files, drive_map, partitions=()) -> tuple[DiskLayout, ...]`

- `drive_map`: `DriveMap`, `Sequence[DriveMapEntry]` (gleichbedeutend mit `DriveMap(entries, None, True)`) oder `None`.
- Bereichsende = min(nächster größerer Start, Tabellenende > Start).
- Unverzeichnete Dateien: Start ab `max(Tabellenende, Ende aller bisherigen)`.
- `display_blocks`:
  - mit Bereichsende: `max(Datei, Bereich)`, bei `gap_tolerated` die Dateilänge;
  - beim letzten Datenträger (`is_last`) zusätzlich bis zum Ende jeder hineinreichenden Partition.
- Hinweise: `FILE_MISSING` „Datei fehlt“ bzw. „Datei fehlt – Größe unbekannt“ (nur wenn Länge 0); `NO_END_MARKER` auf (0,0), wenn `has_end_marker` falsch ist.

## `split_partitions(layouts, partitions)`

Obere Grenze eines Datenträgers: `None`, wenn `is_last`, sonst `owned_end_block`.

## `build_disk_segments(layout, disk_index, parts) -> tuple[DiskSegment, ...]`

- Lückenlos über `[0, display_blocks)`, Zonen laut data-model.
- Partitionsteile: bei `is_last` bis `display_blocks` begrenzt, sonst bis `min(Bereich, display_blocks)`.
- Am Ende wird die Verkürzung angewendet (`display_blocks` je `unstored`-Abschnitt).

## `segments_display_blocks(segments) -> int` (neu)

`round(Σ segment.weight)`: Länge der Zeile für den Vergleich der Balkenbreiten.

## `partition_layout`

- `UNSTORED_KIND`, `UNSTORED_LABEL = "Nicht gespeichert"`, `UNSTORED_COLOR`, `UNSTORED_HATCH_COLOR`, Legendeneintrag.
- `layout_segments` verteilt nach `segment.weight`.
- `segment_label_lines`: `("≈ Nicht gespeichert" | "Nicht gespeichert", "", echte Größe)`.
- `segment_tooltip`: „Nicht gespeichert“, „Bei fester Gerätegröße liest VICE hier Nullen“, Start, echte Größe, ggf. „verkürzt dargestellt“; Partitionen zusätzlich „Nicht gespeichert ab Block …“.

## UI (`partition_bar`, `main_window`)

- `PartitionBarWidget`: grauer `FDiagPattern` für `unstored`-Abschnitte und den grauen Überlagerungsteil von Partitionen; rot wie bisher.
- Legende: Schraffur nach Bezeichnung.
- `main_window._show_disk_set`: Abschnitte immer aufbauen; `display_size_bytes = segments_display_blocks(...) · 512`; Abschnitte an die Ansicht nur bei gültiger Partitionstabelle.
