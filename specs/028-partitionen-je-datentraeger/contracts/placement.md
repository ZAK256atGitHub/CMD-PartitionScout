# Contract: Lagehinweise der Partitionen

## `disk_set.partition_placements(layouts, parts_by_disk)`

- Eingabe: Ergebnis von `build_disk_layouts(files, drive_map, partitions, …)` und `split_partitions(layouts, partitions)`.
- Ausgabe: `dict[partition_id, tuple[PlacementReason, ...]]`, nur betroffene Partitionen.
- Rein (ohne Qt, ohne Dateizugriff), deterministisch.

## `disk_set.build_disk_segments(layout, disk_index, parts, placements=None)`

- Ohne `placements`: Verhalten wie bisher, mit einer Ausnahme: `truncated` ist zusätzlich wahr auf Datenträgern außerhalb der Laufwerkstabelle.
- Mit `placements`: Partitionssegmente tragen `placement_notes` = Sätze der Gründe ihrer Partition.

## Tooltip (`partition_layout.segment_tooltip`)

- `placement_notes` vorhanden: Jeder Satz erscheint als eigene Zeile „⚠ {Satz}“. Die Zeilen `TRUNCATED_NOTE` und `BEHIND_TABLE_END_NOTE` entfallen.
- Sonst wie bisher.

## Analyse-Log

- Schritt „Partitionstabelle lesen“, Eintrag einer übernommenen Partition:
  - ohne Gründe: `INFO`, „{Beschreibung} – übernommen.“
  - mit Gründen: `HINT`, „{Beschreibung} – übernommen. {Satz 1} {Satz 2} …“, Ziel `LogTarget(TARGET_PARTITION, partition_id)`
- Der Eintrag „Sie reicht über das Ende der vorhandenen Dateien hinaus.“ wird nicht mehr aus `extends_beyond_file_end` erzeugt. Derselbe Satz entsteht nur noch als Grund (d).
- `build_open_log` behält seine Signatur und berechnet die Gründe selbst.
- `GLOSSARY` bekommt den Begriff „nicht erreichbar“.

## Sätze (research.md R4)

| kind | Satz |
|---|---|
| `behind_file_end` | Sie reicht über das Ende der Datei {datei} hinaus (ab Block {block}). |
| `missing_disk` | Sie liegt ab Block {block} auf dem fehlenden Datenträger {datei}. / … auf den fehlenden Datenträgern {datei1}, {datei2}. |
| `not_in_map` | Sie liegt ab Block {block} auf {datei}, der nicht in der Laufwerkstabelle steht; HD-DOS erreicht diesen Teil nicht. |
| `behind_table_end` | Sie reicht über das Ende der Laufwerkstabelle hinaus (ab Block {block}); HD-DOS erreicht diesen Teil nicht. |
| `behind_all_files` | Sie reicht über das Ende der vorhandenen Dateien hinaus (ab Block {block}). |

Bei mehreren Dateien für `not_in_map`: „… auf {datei1}, {datei2}, die nicht in der Laufwerkstabelle stehen; …“.
