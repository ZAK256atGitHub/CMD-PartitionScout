# Data Model: Gekürzt eingetragene Laufwerke (015)

Ergänzt [013 data-model.md](../013-tabellenende-nicht-gespeichert/data-model.md).

## DiskNote (geändert)

| Feld | Typ | Bedeutung |
|------|-----|-----------|
| kind | str | u. a. neu `SHORTENED = "shortened"`; `OVERLAPS_NEXT` entfällt |
| short | str | Kurztext in der Zeile |
| detail | str | Tooltip-Text |
| warning | bool = True | neu; `False` → ohne „⚠“, graue Schrift |

`SHORTENED` entsteht, wenn `path` vorhanden, `owned_end_block` bekannt und `file_blocks > range_blocks`; N = `file_blocks − range_blocks`.

## DiskSegment (geändert)

| Feld/Eigenschaft | Bedeutung |
|------------------|-----------|
| kind | `UNUSED_KIND = "unused"` ersetzt `"overlap"` |
| unused_from_blocks: int \| None | neu; lokaler Start der Kreuzschraffur-Überlagerung eines Partitionsteils |
| is_unused | `kind == UNUSED_KIND` (ersetzt `is_overlap`) |
| is_compressible | `is_unstored or is_unused` |
| unused_blocks | Blöcke ab `unused_from_blocks` bis `min(Ende, unstored_from, missing_from)` |

## Zonen einer Zeile (lokale Blöcke, Bereich `A`, Dateiende `F`)

| Zone | Bedingung | Art |
|------|-----------|-----|
| `[0, min(F, A))` | Datei im Bereich | frei/Partition |
| `[A, F)` | Datei länger als Bereich | **Nicht genutzt** (ohne Partition) bzw. Partition mit Kreuzschraffur (nur letzter Datenträger) |
| `[F, A)` | Datei kürzer als Bereich (≥ 2 Blöcke) | Nicht gespeichert |
| sonst | fehlende Datei, jenseits | Nicht vorhanden |

## Validierungsregeln

- `unused_blocks ≥ 0`; keine negativen Längen bei Bereich 0.
- `truncated` eines Partitionsteils ist wahr, wenn `unused_blocks > 0`, `unstored_blocks > 0`, `missing_blocks > 0` oder `extends_beyond_file_end`.
