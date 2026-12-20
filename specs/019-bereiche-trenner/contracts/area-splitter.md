# UI Contract: Trenner zwischen oberem und unterem Bereich

Ersetzt die Höhenregeln aus Spec 014 (oberer Bereich höchstens 320 px) und Spec 017 (Streckfaktoren 3 : 2 bei „Analyse“ über `_update_top_area_height`).

## Layout Contract

- `MainWindow.centralWidget() is MainWindow.area_splitter`, ein vertikaler Splitter mit genau zwei Widgets.
- `area_splitter.widget(0) is top_tabs`; `area_splitter.widget(1) is bottom_area`.
- `bottom_area` enthält in dieser Reihenfolge `disk_view` und `partition_legend`. Die Sichtbarkeit der Legende folgt weiter Spec 010/016.
- `area_splitter.childrenCollapsible()` ist `False`. `top_tabs.maximumHeight()` hat keine Grenze mehr unter `QWIDGETSIZE_MAX`.
- `disk_view.minimumHeight() == DISK_VIEW_MIN_HEIGHT` (134).

## Interaction Contract

- Nach dem ersten Anzeigen bei aktivem Reiter „Partitionen“ oder „DevBlock“ ist `top_tabs.height() == 320`, sofern das Fenster hoch genug ist.
- Beim Wechsel zu „Analyse“ ohne vorheriges Ziehen gilt oben : unten ≈ 3 : 2 (±1 px Rundung).
- Ziehen des Trenners (`splitterMoved`) merkt die Aufteilung für die aktive Gruppe. Ein Wechsel in die andere Gruppe und zurück stellt sie wieder her: bei Tabellen dieselbe Pixelhöhe, bei Analyse dasselbe Verhältnis.
- Ein Wechsel zwischen „Partitionen“ und „DevBlock“ verändert die Aufteilung nicht.
- Öffnen und Schließen einer Projektdatei verändern die Aufteilung nicht.
- Kein Bereich wird kleiner als seine Mindesthöhe.
- Ein neues `MainWindow` beginnt immer mit der Standardaufteilung.
- Das Analyse-Log erhält keine Einträge.

## Test Contract

- `split_sizes` (Modul `area_split`): Standardwerte, gemerkte Werte, Begrenzung durch beide Mindesthöhen, Summe gleich `total`.
- Hauptfenster offscreen bei 1000 × 700: Startwerte beider Gruppen; `area_splitter.moveSplitter(y, 1)` löst `splitterMoved` aus und wird je Gruppe gemerkt; Wiederherstellung nach Gruppenwechsel; Partitionen ↔ DevBlock ohne Änderung; Ziehen über 320 px hinaus möglich (SC-002).
