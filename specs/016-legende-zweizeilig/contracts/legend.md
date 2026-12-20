# Contract: Legende (partition_layout / partition_bar)

## `cmd_partitionscout.partition_layout`

```text
PARTITION_LEGEND_ENTRIES: tuple[tuple[str, str], ...]   # 9 Einträge, Systempartition … Unbekannt
AREA_LEGEND_ENTRIES: tuple[tuple[str, str], ...]        # 4 Einträge, Nicht zugeordnet … Nicht vorhanden
LEGEND_ROWS: tuple[tuple[tuple[str, str], ...], ...]    # (PARTITION_LEGEND_ENTRIES, AREA_LEGEND_ENTRIES)
LEGEND_ENTRIES: tuple[tuple[str, str], ...]             # Zeile 1 + Zeile 2, unverändert 13 Einträge
LEGEND_DESCRIPTIONS: dict[str, str]                     # Bezeichnung → Beschreibung (spec FR-005)
legend_tooltip(label: str) -> str                       # "Bezeichnung\n<umbrochene Beschreibung>"
```

`legend_tooltip` mit unbekannter Bezeichnung liefert nur die Bezeichnung.

## `cmd_partitionscout.partition_bar.PartitionLegendWidget`

```text
entries() -> tuple[tuple[str, str], ...]          # unverändert: LEGEND_ENTRIES
rows() -> tuple[tuple[tuple[str, str], ...], ...] # LEGEND_ROWS
entry_rects() -> list[tuple[str, QRect]]          # Trefferrechteck je Eintrag, in Widget-Koordinaten
entry_at(pos: QPoint) -> str | None               # Bezeichnung unter pos oder None
sizeHint()          # Breite der breiteren Zeile + Ränder, Höhe 2 Zeilen
minimumSizeHint()   # Breite 0, Höhe 2 Zeilen
event(QEvent.ToolTip) # Tooltip legend_tooltip(label) oder hideText + ignore
```

- `focusPolicy()` = `NoFocus`; Klicks lösen nichts aus.
