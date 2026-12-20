# Data Model: Zweizeilige Legende mit Tooltips

## Legendenpunkt

| Feld | Herkunft | Regel |
|------|----------|-------|
| Bezeichnung | `LEGEND_ROWS[i][j][0]` | unverändert gegenüber bisheriger Legende |
| Farbe | `LEGEND_ROWS[i][j][1]` | unverändert |
| Schraffur | `LEGEND_HATCHES[label]` (partition_bar) | nur Nicht zugeordnet / gespeichert / genutzt / vorhanden |
| Zeile | Index in `LEGEND_ROWS` | 0 = 9 Partitionstypen, 1 = 4 besondere Bereiche |
| Beschreibung | `LEGEND_DESCRIPTIONS[label]` | Text laut spec.md FR-005, für jede Bezeichnung vorhanden |

## Abgeleitete Werte

- `LEGEND_ENTRIES` = Zeile 0 + Zeile 1 (13 Einträge, bisherige Reihenfolge).
- `legend_tooltip(label)` = Bezeichnung, dann Beschreibung auf höchstens 60 Zeichen je Zeile umbrochen, getrennt durch `\n`.
- Trefferrechteck eines Eintrags (Widget): links ab Farbfeld, Breite = Farbfeld + Abstand + Textbreite, Höhe = Zeilenhöhe.
