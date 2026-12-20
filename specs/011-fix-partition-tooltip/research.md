# Research: Lesbare Tooltips der Partitionsblöcke

## R1 – Ursache des schwarzen Tooltips

**Decision**: Ursache sind die Stylesheets ohne Selektor in `DiskPlaceholderWidget` und `PartitionBarWidget`.

**Rationale**: `QToolTip.showText(pos, text, w)` setzt bei aktivem Stylesheet-Stil das Widget `w` als „Stylesheet-Eltern“ des `QTipLabel`. Alle Regeln von `w` und seinen Vorfahren, die auf `QTipLabel` passen, werden angewendet. Regeln ohne Selektor passen auf jedes Widget. Experiment (offscreen, `test_data`-Werte von `drive56.dhd`):

| Variante | Tooltip-Hintergrund |
|----------|---------------------|
| Ist-Zustand | `#000000` (100 % der Pixel, Text unsichtbar) |
| nur Balken-Stylesheet entfernt | `#d8d8d8` (Platzhalter-Regel greift, kein Standard-Tooltip) |
| Balken-Stylesheet entfernt + Platzhalter-Regel `#diskPlaceholder { … }` | `#ffffdc` mit Text `#000000` = Palette `ToolTipBase`/`ToolTipText` |

**Alternatives considered**:
- `QToolTip.showText(..., None)`: Tooltip ohne Stylesheet-Bezug, verliert aber die Bindung an das Widget (Ausblenden beim Verlassen) — verworfen.
- Eigenes Tooltip-Stylesheet `QToolTip { … }` mit festen Farben: widerspricht FR-003 (Systemaussehen) und dunklen Farbschemata — verworfen.
- `setPalette` am Tooltip: wird vom Stylesheet überschrieben — wirkungslos.

## R2 – Nachweis im Test

**Decision**: Den sichtbaren `QTipLabel` über `QApplication.topLevelWidgets()` finden, mit `grab()` rendern und prüfen: (a) häufigste Pixelfarbe = `ToolTipBase` der Anwendungspalette, (b) Kontrast `ToolTipText`/Hintergrund ≥ 4,5:1, (c) Text-Pixel vorhanden.

**Rationale**: Funktioniert im offscreen-Backend (im Experiment verifiziert) und prüft das tatsächlich gerenderte Ergebnis statt einer Konfiguration.

## R3 – Aussehen der Ansicht unverändert

**Decision**: Der Balken zeichnet seinen Hintergrund nicht selbst (`WA_StyledBackground` aus, kein `autoFillBackground`); ohne Stylesheet bleibt er transparent. Der Marker hat ein eigenes Stylesheet. Der Platzhalter behält Farbe und Rahmen über den Selektor. Bestehende Pixeltests (`test_partition_bar.py`) sichern das ab; zusätzlich wird der Hintergrund des Platzhalters ohne Partitionen geprüft.
