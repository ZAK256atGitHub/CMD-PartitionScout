# Contract: PartitionBarWidget & PartitionLegendWidget

## `partition_layout.py` (Qt-frei)

```text
MIN_BLOCK_WIDTH = 6
build_segments(partitions: Sequence[PartitionEntry], file_size_bytes: int) -> tuple[DiskSegment, ...]
layout_segments(segments, total_blocks: int, bar_width: int, min_width: int = MIN_BLOCK_WIDTH) -> list[tuple[int, int]]
segment_color(segment) -> str
segment_label_lines(segment) -> tuple[str, str, str]
segment_tooltip(segment) -> str
LEGEND_ENTRIES: tuple[tuple[str, str], ...]   # 10 Einträge
marker_pixel_in_segments(position_blocks: float, segments, geometries, marker_width=2) -> int | None
```

Beschriftung Partition: `"{nr}: {name}"` (mit Präfix `"⚠ "` wenn gekürzt), `"{typ}"`, `"{format_size}"`.
Beschriftung frei: `"Nicht zugeordnet"`, `""`, `"{format_size}"`.

Tooltip Partition (Zeilen): `Partition {nr}: {name}` · `Typ: {typ}` · `Start: {start} Blöcke` · `Größe: {size} Blöcke ({format_size})` · ggf. `⚠ Reicht über das Dateiende hinaus`.
Tooltip frei: `Nicht zugeordnet` · `Start: {start} Blöcke` · `Größe: {size} Blöcke ({format_size})`.

## `PartitionBarWidget(QWidget)`

- Kind des `DiskPlaceholderWidget`, Geometrie = `placeholder.rect()`, unter dem Marker.
- `set_segments(segments, total_blocks)`; `segments` leer ⇒ zeichnet nichts (grauer Platzhalter sichtbar).
- `segment_geometries() -> list[tuple[int, int]]` (für Tests), neu berechnet bei Resize.
- `segment_at(x: int) -> DiskSegment | None`
- `marker_pixel(relative_position: float | None, width: int) -> int | None` – blockrelative Markerposition; `None`, wenn kein Abschnitt passt (Platzhalter nutzt dann die dateiproportionale Position)
- `set_selected_key(key | None)`; `selected_key`
- Signal `segment_clicked(object)` – Schlüssel des angeklickten Abschnitts.
- Linksklick auf Abschnitt ⇒ `segment_clicked(key)`; Tooltip über `segment_tooltip`.
- Minimum-/Size-Hint 0 Breite (keine Rückwirkung auf Fensterbreite).

## `PartitionLegendWidget(QWidget)`

- Zeigt `LEGEND_ENTRIES` als Farbkästchen + Text, horizontal mit Umbruch-freier Anordnung.
- `entries() -> tuple[tuple[str, str], ...]`; nicht interaktiv, nicht fokussierbar.
- Sichtbarkeit wird von `MainWindow` gesteuert.
