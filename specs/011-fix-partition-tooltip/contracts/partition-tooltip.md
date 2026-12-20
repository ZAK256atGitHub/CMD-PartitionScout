# UI-Contract: Tooltip eines Partitionsblocks

Ergänzt `specs/010-partitionen-grafikansicht/contracts/partition-bar.md`.

- Auslöser: `QEvent.ToolTip` über einem Segment von `PartitionBarWidget` → `QToolTip.showText(globalPos, segment_tooltip(segment), bar)`; außerhalb eines Segments kein Tooltip (unverändert).
- Inhalt: `segment_tooltip(segment)` (unverändert).
- Aussehen: Hintergrund = `QApplication.palette().color(ToolTipBase)`, Text = `ToolTipText`; keine Stylesheet-Regel der Datenträgeransicht wirkt auf das Tooltip-Label.
- Invariante: Kein Widget in der Vorfahrenkette des Balkens setzt ein Stylesheet mit Regeln ohne Selektor.
