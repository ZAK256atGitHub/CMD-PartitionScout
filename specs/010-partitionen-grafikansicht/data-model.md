# Data Model: Partitionen in der grafischen Datenträgerdarstellung

## DiskSegment (frozen dataclass, `partition_layout.py`)

| Feld | Typ | Bedeutung |
|---|---|---|
| `kind` | `"partition" \| "free"` | Partition oder „Nicht zugeordnet“ |
| `start_blocks` | `int` | Startblock ab Dateianfang (nach Klemmung) |
| `size_blocks` | `int` | Dargestellte Größe in Blöcken (≥ 0, ggf. gekürzt) |
| `partition` | `PartitionEntry \| None` | Bezug bei `kind == "partition"` |
| `truncated` | `bool` | Partition reicht über das Dateiende hinaus |

Abgeleitet:
- `key`: `("partition", partition.partition_id)` oder `("free", start_blocks)` – Auswahlschlüssel.
- `size_bytes = size_blocks * 512`.

**Regeln**
- Abschnitte sind nach `start_blocks` aufsteigend, lückenlos und decken `[0, total_blocks)` ab.
- Partitionen mit `start_scsi_blocks ≥ total_blocks` erzeugen keinen Abschnitt.
- Überlappende Partition: Start auf Ende des Vorgängers geklemmt; `size_blocks` kann 0 sein.
- `truncated = partition.extends_beyond_file_end or (Start + Größe > total_blocks)`.
- Freie Abschnitte mit Größe 0 entstehen nicht.

## SegmentGeometry

`(x: int, width: int)` je Abschnitt, Ergebnis von `layout_segments(segments, total_blocks, bar_width, min_width=6)`.

**Regeln**: `x[0] == 0`, `x[i+1] == x[i] + width[i]`, `Σ width == bar_width`, alle `width ≥ 0`; `width ≥ min_width`, sofern `bar_width ≥ n · min_width`.

## Selection (in `DiskView`)

`selected_key: tuple | None`

Zustandsübergänge:
- `None` → Klick Block / Tabellenzeile → `key`
- `key` → Klick anderer Block / andere Zeile → neuer `key`
- beliebig → Esc, `set_disks`, `clear`, `remove_disk` des betroffenen Datenträgers → `None`
- Ein unbekannter Schlüssel (z. B. ID nicht vorhanden) → `None`

## Farbzuordnung

`PARTITION_TYPE_COLORS: dict[int, str]`, `UNKNOWN_TYPE_COLOR`, `FREE_COLOR`; `LEGEND_ENTRIES: tuple[(label, color), ...]` mit 10 Einträgen in fester Reihenfolge (System, Native, 1541, 1571, 1581, 1581CPM, Print Queue, Foreign, Unbekannt, Nicht zugeordnet). Werte siehe [research.md](research.md) R4.
