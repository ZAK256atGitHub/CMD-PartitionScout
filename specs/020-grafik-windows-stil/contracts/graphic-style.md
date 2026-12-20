# Contract: Darstellung des Grafikbereichs

Sichtbares Verhalten und Programmierschnittstellen, auf die sich Tests und andere Module verlassen.

## `partition_layout` (Qt-frei)

- `STRIP_HEIGHT: int = 10`, `BLOCK_GAP: int = 2`, `PARTITION_BODY_COLOR = "#ffffff"`
- `FREE_STRIP_COLOR = "#000000"`, `UNSTORED_STRIP_COLOR = UNUSED_STRIP_COLOR = "#4a4a4a"`, `MISSING_STRIP_COLOR = "#d00000"`
- `segment_strip_color(segment) -> str`: Leistenfarbe nach [data-model.md](../data-model.md)
- `block_geometries(slots, gap=BLOCK_GAP, min_width=MIN_BLOCK_WIDTH) -> list[tuple[int, int]]`
- `LEGEND_STRIP_COLORS: dict[str, str]`: Leistenfarbe je Sonderbereich der Legende
- unverändert: `layout_segments`, `segment_color`, `LEGEND_ENTRIES`, `LEGEND_ROWS`, Beschriftungen, Tooltips

## `PartitionBarWidget`

- `segment_geometries()`: Slots (unverändert lückenlos, Summe = Breite)
- `block_geometries()`: neu, gezeichnete Blöcke
- `segment_rect(i)`: Rechteck des gezeichneten Blocks
- `segment_at(x)`: Segment, dessen gezeichneter Block `x` enthält, sonst `None` (Fuge)
- `segment_clicked`, `set_selected_key`, `selected_key`, `marker_pixel`: Verhalten unverändert

## `disk_view`

- `PLACEHOLDER_HEIGHT = 80`
- `rows_container`: weißer Hintergrund, feste helle Palette, Abstand 0
- `DiskRowWidget`: Trennlinie unten (`ROW_SEPARATOR_COLOR`), `information` grau (`INFORMATION_BACKGROUND`), `icon` (`DriveIconWidget`) vor dem Titel
- `DiskInformationFrame.set_marked(True)`: Stylesheet enthält zusätzlich `border: 2px solid palette(highlight)`
- `DiskPlaceholderWidget`: mit Segmenten weiß und rahmenlos, ohne Segmente grau `#d8d8d8` mit Rahmen `#888888`
- unverändert: Signale `selection_changed`, `disk_clicked`; `select_key`, `mark_disk`, `ensure_key_visible`; Label-Texte und Reihenfolge im Infofeld
