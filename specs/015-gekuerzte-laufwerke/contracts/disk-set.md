# Contract: Änderungen an `disk_set`, `partition_layout` und Ansicht (015)

Ergänzt [013 contracts/disk-set.md](../../013-tabellenende-nicht-gespeichert/contracts/disk-set.md).

## `build_disk_layouts(...)`

- `OVERLAPS_NEXT` entfällt. Ist eine vorhandene Datei länger als ihr Bereich (`owned_end_block` bekannt), entsteht `DiskNote(SHORTENED, "gekürzt eingetragen (N Blöcke ungenutzt)" | "… (1 Block ungenutzt)", detail, warning=False)`.
- Alle übrigen Hinweise: `warning=True` (unverändert).
- `display_blocks`, Bereiche, `is_last`, `gap_tolerated`: unverändert.

## `build_disk_segments(layout, disk_index, parts)`

- Zone `[Bereich, Dateiende)` ohne Partition → `UNUSED_KIND`.
- Partitionsteil mit `max(start, Bereich) < min(end, Dateiende)` → `unused_from_blocks = max(start, Bereich)`, `truncated = True`.
- Zum Schluss `compress_unstored` (staucht `unstored` und `unused` gemeinsam).

## `partition_layout`

- Entfällt: `OVERLAP_KIND`, `OVERLAP_LABEL`, `OVERLAP_COLOR`, `is_overlap`.
- Neu: `UNUSED_KIND`, `UNUSED_LABEL = "Nicht genutzt"`, `UNUSED_COLOR`, `UNUSED_HATCH_COLOR`, `UNUSED_EXPLANATION = "Hinter dem Ende laut Laufwerkstabelle, für HD-DOS nicht erreichbar"`, `BEHIND_TABLE_END_NOTE = "⚠ Liegt hinter dem Ende laut Laufwerkstabelle"`.
- `LEGEND_ENTRIES`: „Nicht genutzt“ nach „Nicht gespeichert“.
- `compress_unstored`: Summe über `is_compressible`.
- `segment_color`: `UNUSED_COLOR` für `unused`.
- `segment_label_lines`: `("≈ Nicht genutzt" | "Nicht genutzt", "", echte Größe)`.
- `segment_tooltip(unused)`: „Nicht genutzt“, Erklärung, Start, echte Größe, ggf. „verkürzt dargestellt“.
- `segment_tooltip(partition)`: zusätzlich „Nicht genutzt ab Block … (N Blöcke, Größe)“ und `BEHIND_TABLE_END_NOTE`, wenn `unused_blocks > 0`; `TRUNCATED_NOTE` nur, wenn der Teil über das Dateiende reicht (`unstored`/`missing`/`extends_beyond_file_end`).

## UI

- `partition_bar`: `DiagCrossPattern` in `UNUSED_HATCH_COLOR` für `unused`-Abschnitte, die Überlagerung von Partitionsteilen und die Legende.
- `disk_view`: Hinweis mit `warning` → „⚠ kurz“ in `#b00000`; ohne → „kurz“ in `#707070`.
