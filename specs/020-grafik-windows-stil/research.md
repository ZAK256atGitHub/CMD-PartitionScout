# Research: Grafikbereich im Stil der Windows-Datenträgerverwaltung

## R1 – Fugen ohne Änderung der proportionalen Aufteilung

- **Decision**: `layout_segments` liefert weiterhin lückenlose Slots, die zusammen die ganze Balkenbreite füllen. Die Leiste wird mit `min_width = MIN_BLOCK_WIDTH + BLOCK_GAP` (6 + 2) aufgerufen. `block_geometries(slots)` zieht von jedem Slot außer dem letzten rechts `BLOCK_GAP` ab, sofern danach noch mindestens `MIN_BLOCK_WIDTH` übrig bleibt. Sonst bleibt der Slot ungekürzt, die Fuge entfällt also (Edge Case der Spec). `segment_geometries()` gibt weiter die Slots zurück, neu ist `block_geometries()`. `segment_rect`, `segment_at`, die Auswahl, der Warnrahmen und der Marker beziehen sich auf die gezeichneten Blöcke.
- **Rationale**: Proportionen, Mindestbreite und die bestehenden Summen- und Proportionstests bleiben gültig. Ein Klick in die Fuge liegt in keinem gezeichneten Block und bewirkt nichts (FR-018). Über der Fuge erscheint kein Tooltip (FR-014).
- **Alternatives considered**: Die Fugen in `layout_segments` einrechnen. Das hätte die Wasserfüll-Logik und viele Tests geändert und wurde verworfen.

## R2 – Leiste und Körper

- **Decision**: `STRIP_HEIGHT = 10`. Die Leiste füllt `QRect(x, 0, w, STRIP_HEIGHT)` mit `segment_strip_color(segment)`, der Körper liegt darunter. Partitionen bekommen den Körper `PARTITION_BODY_COLOR = "#ffffff"`. Sonderbereiche behalten im Körper ihre bisherige Füllfarbe (`segment_color`) und Schraffur. Teilüberlagerungen (nicht gespeichert, nicht genutzt, nicht vorhanden) werden nur im Körper gezeichnet. Darüber kommt ein Rahmen in `BORDER_COLOR` um den ganzen Block. Text steht im Körper mit dem Abstand `TEXT_PADDING`. `PLACEHOLDER_HEIGHT` steigt von 72 auf 80, damit drei Textzeilen sicher in den Körper passen (Annahme der Spec).
- **Leistenfarben der Sonderbereiche**: „Nicht zugeordnet“ `#000000`, „Nicht gespeichert“ und „Nicht genutzt“ `#4a4a4a`, „Nicht vorhanden“ `#d00000`. Das Dunkelgrau unterscheidet sich von den Schraffurfarben `#6e6e6e` und `#7a7a7a`, damit Schraffurtests eindeutig bleiben.
- **Alternatives considered**: Leiste mit eigenem Rahmen. Der zusätzliche Strich wäre bei schmalen Blöcken unruhig und wurde verworfen.

## R3 – Auswahl, Warnung, Marker

- **Decision**: Die Auswahl (Punktraster und 3-px-Rahmen in der Hervorhebungsfarbe) und der rote gestrichelte Warnrahmen werden über den ganzen gezeichneten Block gelegt, wie bisher. Der Marker bleibt ein eigenes Kind-Widget über die volle Höhe des Platzhalters. Seine Position rechnet `marker_pixel_in_segments` mit den gezeichneten Blöcken, er liegt also nie in einer Fuge.

## R4 – Platzhalter-Hintergrund

- **Decision**: Mit Blöcken ist der Platzhalter weiß und rahmenlos, damit die Fugen in der Zeilenfarbe erscheinen. Ohne Blöcke (keine gültige Partitionstabelle) bleibt er wie bisher grau `#d8d8d8` mit Rahmen `#888888` (Spec 010 FR-009, bestehender Test). Das Stylesheet bleibt über den Objektnamen begrenzt (Spec 011).

## R5 – Zeilen, Infofeld, Symbol, helle Darstellung

- **Decision**:
  - `rows_container` bekommt `autoFillBackground` und eine eigene Palette (Window `#ffffff`, WindowText `#000000`, Text `#000000`). Paletten vererben sich an die Kinder, die Tooltips nutzen weiter die Systempalette. Der Abstand im Layout ist 0, die Ränder sind 0.
  - `DiskRowWidget` zeichnet unten eine 1-px-Linie `ROW_SEPARATOR_COLOR = "#c8c8c8"`. Seine Ränder sind links 0 (das Infofeld steht bündig) und rechts sowie oben und unten 6 px rund um den Balken.
  - Das Infofeld hat den Hintergrund `INFORMATION_BACKGROUND = "#ececec"` per Stylesheet `QFrame#diskInformation { background-color: …; }`. Ist es markiert, kommt `border: 2px solid palette(highlight);` hinzu. Die Rahmenform `Box` entfällt.
  - Das Symbol ist ein `DriveIconWidget(QWidget)` von 18 × 14 px, das ein graues abgerundetes Gehäuse mit dunkler Leiste und grüner Betriebsleuchte zeichnet. Es steht in einem `QHBoxLayout` vor dem Titel. Weil es kein `QLabel` ist und das Titel-Label direktes Kind des Infofelds bleibt, ändern sich die Label-Listen und die `parentWidget`-Annahmen der Tests nicht.
- **Rationale**: Das ergibt das Windows-ähnliche Zeilenbild (FR-001 bis FR-004) und eine stets helle Darstellung (FR-017), ohne die Klick- und Markierungslogik aus Spec 014 anzufassen.
- **Alternatives considered**: Systemsymbol über `QStyle.SP_DriveHDIcon`. Der Benutzer wollte ein schlichtes, selbst gezeichnetes Symbol, daher verworfen.

## R6 – Legende

- **Decision**: Einträge und Reihenfolge bleiben (`LEGEND_ENTRIES`). Kästchen der Partitionstypen werden ganz in der Typfarbe gefüllt, was der Leistenfarbe entspricht. Kästchen der Sonderbereiche haben oben einen 4 px hohen Streifen in der Leistenfarbe (`LEGEND_STRIP_COLORS`), darunter Füllung und Schraffur wie bisher.

## R7 – Bestehende Tests

- **Decision**: `test_blocks_are_painted_in_type_colors` prüft die Typfarbe in der Leiste und Weiß im Körper. Die Tests für Auswahl, Tooltip, Klick und Marker nutzen weiter `segment_rect` und `segment_geometries` und sollten ohne Änderung bestehen. Neue Tests decken `block_geometries`, Fugenklick, Leistenfarben der Sonderbereiche, Legenden-Streifen, Zeilenhintergrund, Trennlinie, Symbol und helle Palette ab.
