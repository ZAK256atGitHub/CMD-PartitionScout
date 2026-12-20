# Research: Zweizeilige Legende mit Tooltips

## R1 – Tooltip auf einem selbst gezeichneten Widget

- **Decision**: `PartitionLegendWidget.event()` behandelt `QEvent.Type.ToolTip` wie `PartitionBarWidget`: Eintrag unter der Mausposition suchen; gefunden → `QToolTip.showText(globalPos, legend_tooltip(label), self)`, sonst `QToolTip.hideText()` und `event.ignore()`. `WA_TransparentForMouseEvents` entfällt, sonst erreicht das Ereignis das Widget nicht.
- **Rationale**: Gleiche Technik wie im Balken (Spec 010/011), keine Kind-Widgets, `minimumSizeHint` bleibt 0 breit.
- **Alternatives considered**: Ein `QLabel` je Eintrag mit `setToolTip` – erzwingt Mindestbreiten im Layout und ändert die Zeichnung (verworfen).

## R2 – Klicks und Fokus

- **Decision**: Kein `mousePressEvent`; das Standardverhalten von `QWidget` ignoriert den Klick. `FocusPolicy.NoFocus` bleibt.
- **Rationale**: FR-006 – Legende bleibt rein informativ.

## R3 – Umbruch der Tooltip-Texte

- **Decision**: `legend_tooltip` umbricht die Beschreibung mit `textwrap.wrap(..., width=60)` und liefert reinen Text mit Zeilenumbrüchen.
- **Rationale**: Qt-Tooltips mit reinem Text brechen nicht selbst um; Beschreibungen bis ~170 Zeichen würden sonst sehr breit. Reiner Text wie die übrigen Tooltips (`segment_tooltip`).
- **Alternatives considered**: Rich-Text-Tooltip mit fester Breite – Formatwechsel gegenüber den übrigen Tooltips (verworfen).

## R4 – Zeilenaufteilung und Rückwärtskompatibilität

- **Decision**: `LEGEND_ROWS = (PARTITION_LEGEND_ENTRIES, AREA_LEGEND_ENTRIES)`; `LEGEND_ENTRIES = Zeile 1 + Zeile 2` (Reihenfolge wie bisher). Die Höhe ist `2 × Zeilenhöhe + Ränder`, die `sizeHint`-Breite die der breiteren Zeile.
- **Rationale**: Bestehende Tests und `entries()` bleiben gültig; Breite sinkt auf etwa 60 % (SC-002).

## R5 – Trefferbereich eines Eintrags

- **Decision**: Rechteck von Farbfeld-Links bis Ende der Beschriftung über die volle Zeilenhöhe; Abstände zwischen den Einträgen und Ränder gehören zu keinem Eintrag. Abgeschnittene Einträge behalten ihr volles Rechteck; Qt liefert Tooltip-Ereignisse nur für sichtbare Positionen.
- **Rationale**: FR-004, Szenario 2 und 3 der Story 2.
