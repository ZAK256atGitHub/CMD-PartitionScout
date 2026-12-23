# Data Model: Dunkler Grafikbereich

Keine Änderung an Dateien oder an den Ergebnissen der Auswertung.

## GraphicColors (`graphic_colors.py`, ohne Qt)

Unveränderlicher Satz aller modusabhängigen Farben, Felder und Werte in [contracts/graphic-colors.md](contracts/graphic-colors.md).

- Instanzen: `LIGHT`, `DARK`; jedes Feld ist Pflicht und eine Farbe der Form `#rrggbb`.
- `graphic_colors(dark: bool) -> GraphicColors` wählt die Instanz.

## Geänderte Bestandteile

| Bestandteil | Änderung |
|---|---|
| `segment_color`, `segment_strip_color` | zusätzlicher Parameter `colors`, Vorgabe `LIGHT` |
| Farben der Sonderbereiche in der Legende | Füllung und Leiste je Beschriftung aus `GraphicColors`; Einträge, Reihenfolge und Tooltips gleich |
| `CmdHdMarker.color` | entfällt; die Farbe kommt aus `GraphicColors.marker` |

## Zustand beim Wechsel

Maßgeblich ist allein die aktuelle Palette, es gibt kein gespeichertes Feld „dunkel“.

`PaletteChange` an `DiskView` → Palette des Zeilenbehälters und Farben der Hinweise neu → alles zeichnet sich neu. Unverändert bleiben Zeilen, `selected_key`, `marked_disk_index`, `deleted_ranges`, Scrollposition und Aufteilung des Fensters.
