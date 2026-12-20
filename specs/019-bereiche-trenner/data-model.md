# Data Model: Ziehbarer Trenner zwischen oberem und unterem Bereich

Nur Laufzeitzustand im Hauptfenster, nichts wird gespeichert.

## Reitergruppe

| Wert | Reiter | Gemerkter Wert | Standard (`None`) | Streckfaktoren oben : unten |
|------|--------|----------------|-------------------|-----------------------------|
| `GROUP_TABLES` | Partitionen, DevBlock | Höhe oben in Pixeln (`int`) | `DEFAULT_TABLES_TOP_HEIGHT = 320` | 0 : 1 |
| `GROUP_ANALYSIS` | Analyse | Anteil oben an der Gesamthöhe (`float`, 0 < x < 1) | `DEFAULT_ANALYSIS_RATIO = (3, 2)` → 0,6 | 3 : 2 |

Zuordnung: `group_for(widget)` liefert `GROUP_ANALYSIS` für `analysis_log_view`, sonst `GROUP_TABLES`.

## Aufteilung (`MainWindow._stored_split`)

- `dict[group, int | float | None]`, beide Einträge beim Start `None`.
- **Setzen**: nur in `splitterMoved`, für die gerade aktive Gruppe.
- **Lesen**: beim ersten Anzeigen und bei jedem Wechsel der Gruppe.
- **Lebensdauer**: bis zum Beenden. Öffnen und Schließen von Projektdateien ändern nichts.

## Berechnung `split_sizes(group, total, stored, top_min, bottom_min) -> (top, bottom)`

1. Wunschhöhe oben: Tabellen → `stored` oder 320; Analyse → `round(total × (stored oder 0,6))`.
2. Begrenzen: `top = max(top_min, min(top, total − bottom_min))`. Ist das Fenster zu niedrig für beide Mindesthöhen, gewinnt die Mindesthöhe oben; den Rest regelt der Splitter über die Mindestgrößen (das Fenster kann dann nicht niedriger werden).
3. `bottom = total − top`.

Rein rechnend, ohne Qt-Widgets, damit es einzeln testbar ist.
