# Research: Ziehbarer Trenner zwischen oberem und unterem Bereich

## R1 – Bauteil für den Trenner

- **Decision**: Ein `QSplitter(Qt.Orientation.Vertical)` wird zum zentralen Widget des Hauptfensters (`area_splitter`). Er enthält zwei Widgets: `top_tabs` und `bottom_area` (ein `QWidget` mit `QVBoxLayout` ohne Ränder und Abstand, darin `disk_view` und `partition_legend`). Dazu `setChildrenCollapsible(False)`, `setOpaqueResize(True)` und eine etwas breitere Griffleiste (`setHandleWidth(6)`), damit man sie leicht trifft.
- **Rationale**: Der Splitter bringt die Zeigerform für vertikales Verschieben (FR-002), das fortlaufende Anpassen (FR-003) und die Beachtung von Mindestgrößen mit. Die Legende bleibt im unteren Bereich (Annahme der Spec).
- **Alternatives considered**: Ein eigener Griff im `QVBoxLayout` mit Mausverfolgung. Das wäre mehr Code für dasselbe Verhalten und wurde verworfen. Drei Widgets im Splitter (Legende eigenständig) würden einen zweiten Trenner bringen, den die Spec nicht will.

## R2 – Mindesthöhen (FR-004)

- **Decision**: `childrenCollapsible` ist aus. Oben gilt die `minimumSizeHint` des Reiter-Widgets (gemessen etwa 189 px: Reiterleiste und einige Zeilen). Unten bekommt `disk_view` eine Mindesthöhe `DISK_VIEW_MIN_HEIGHT = 134` (eine Laufwerkszeile mit 110 px plus 2 × 12 px Rand). Die sichtbare Legende kommt im Container automatisch hinzu.
- **Rationale**: So lässt sich kein Bereich zuklappen, und unten bleibt immer mindestens eine Laufwerkszeile erkennbar (SC-005). Weitere Laufwerke werden wie bisher in `disk_view` gescrollt.
- **Alternatives considered**: Nur die eingebauten Mindestgrößen. Unten wären das nur etwa 68 px, damit wäre kaum eine Zeile sichtbar (verworfen).

## R3 – Aufteilung je Reitergruppe (FR-006/FR-007/FR-008)

- **Decision**: Es gibt zwei Gruppen, `GROUP_TABLES` (Partitionen, DevBlock) und `GROUP_ANALYSIS`. Je Gruppe wird ein Wert gemerkt, der anfangs `None` ist. Das Signal `splitterMoved` setzt nur den Wert der gerade aktiven Gruppe: bei Tabellen die Pixelhöhe oben, bei Analyse den Anteil oben an der Gesamthöhe (0…1). Beim Wechsel in eine andere Gruppe und beim ersten `showEvent` werden die Größen aus `area_split.split_sizes(group, total, stored, top_min, bottom_min)` gesetzt. Ein Wechsel innerhalb einer Gruppe (Partitionen ↔ DevBlock) setzt nichts neu.
- **Rationale**: Die Startwerte entsprechen genau dem heutigen Verhalten, gemessen bei 1000 × 700: oben 320, bei Analyse 407 : 271 (SC-004). Bei Tabellen ist die absolute Höhe die natürliche Größe (die Tabelle soll „n Zeilen“ zeigen), bei Analyse das Verhältnis (wie heute 3 : 2). Gemerkt wird nur, was der Benutzer gezogen hat. Darum werden programmatische Größenänderungen (Fenster, Reiterwechsel) nie fälschlich als Benutzerwunsch gespeichert. `splitterMoved` wird nur durch den Benutzer ausgelöst, nicht durch `setSizes`.
- **Alternatives considered**: (a) Beim Wechsel immer `sizes()` der alten Gruppe sichern. Dann würde jede Fenster-Größenänderung ungewollt zum „gezogenen“ Wert (verworfen). (b) Für beide Gruppen das Verhältnis merken. Dann würde die Tabelle beim Vergrößern des Fensters mitwachsen, anders als heute (verworfen).

## R4 – Verhalten bei Fenster-Größenänderung

- **Decision**: Die Streckfaktoren des Splitters werden je Gruppe gesetzt: Tabellen `(0, 1)`, Analyse `(3, 2)`. Sie gelten für Größenänderungen, solange die Gruppe aktiv ist.
- **Rationale**: Das entspricht dem bisherigen Verhalten aus Spec 017 und der Annahme der Spec. Beim nächsten Gruppenwechsel rechnet `split_sizes` mit der aktuellen Gesamthöhe neu und begrenzt dabei auf die Mindesthöhen.

## R5 – Bestehende Tests

- **Decision**: `test_upper_area_has_partition_and_devblock_tabs` prüft statt `maximumHeight() == 320`, dass oben nach dem Anzeigen 320 px hoch ist. `test_upper_area_grows_while_analysis_is_active` prüft Höhen statt `maximumHeight`. `test_main_window_places_partition_table_above_disk_view` prüft `area_splitter.widget(0) is top_tabs` und dass `disk_view` und die Legende in `widget(1)` liegen.
- **Rationale**: Die feste Grenze entfällt mit FR-005. Das sichtbare Startverhalten bleibt gleich und wird weiter geprüft.
