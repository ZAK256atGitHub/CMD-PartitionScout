# Research: Dunkler Grafikbereich

Geprüft am 23.12.2026 mit PySide6 6.12.1 (Plattform `offscreen`, Stile Standard, Fusion und Windows).

## R1 – Wer entscheidet, ob es dunkel ist?

- **Decision**: `is_dark(palette)` aus `item_delegate.py` (Helligkeit der Rolle `Base` unter 128), wie bei Tabellen und Bäumen seit Spec 040.
- **Rationale**: Eine einzige Regel für alle Ansichten (FR-002); erfasst auch eigene Farbschemata des Desktops ohne ausdrücklichen Dunkelmodus.
- **Alternatives considered**: `QStyleHints.colorScheme()` – meldete im Versuch `Unknown` und kennt eigene Farbschemata nicht; die Tabellen könnten dann anders entscheiden als die Grafik.

## R2 – Wo stehen die Farben?

- **Decision**: Neues Modul `graphic_colors.py` ohne Qt: unveränderliche Klasse `GraphicColors` mit den Instanzen `LIGHT` und `DARK` und der Funktion `graphic_colors(dark)`. Alle modusabhängigen Farben aus `partition_layout.py`, `partition_bar.py` und `disk_view.py` ziehen dorthin um. `PARTITION_TYPE_COLORS` und `UNKNOWN_TYPE_COLOR` bleiben in `partition_layout.py`, weil sie in beiden Modi gelten (FR-004) und `tools/banner.py` sie von dort nutzt.
- **Rationale**: Beide Farbsätze stehen vollständig nebeneinander und lassen sich ohne Oberfläche auf Kontraste prüfen; eine fehlende dunkle Farbe fällt schon beim Anlegen von `DARK` auf. `partition_layout.py` bleibt frei von Qt.
- **Alternatives considered**: Dunkle Farben aus den hellen berechnen – Kontraste und Unterscheidbarkeit wären Zufall. Zuordnung hell → dunkel wie `DARK_VARIANTS` – gleiche helle Werte mit verschiedener Bedeutung (z. B. `#d00000` für Leiste, Schraffur und Warnrand) ließen sich nicht trennen.

## R3 – Stylesheets im Grafikbereich entfallen

- **Befund**: Unter einem Widget mit Stylesheet erreicht ein Wechsel der Anwendungspalette die Kinder nicht. Im Versuch blieben `palette(highlight)` im Rahmen des Infofelds und die Hervorhebungsfarbe des Balkens nach dem Wechsel auf dem alten Wert. Aus derselben Ursache stand in Spec 040 helle Schrift auf hellem Infofeld.
- **Decision**: Infofeld, Platzhalter, Marker und Beschriftungen kommen ohne Stylesheet aus. Flächen und Rahmen zeichnet `paintEvent`, Schriftfarben kommen aus der Palette, Fettschrift aus der Schriftart.
- **Rationale**: Die Palette vererbt sich dann normal, auch die Hervorhebungsfarbe (FR-007). Ein Prototyp war im hellen Modus **pixelgleich** mit dem heutigen Bild, mit und ohne Auswahl und Markierung. Bedingung: Das markierte Infofeld erhält 2 px Innenrand, weil der Rahmen des Stylesheets den Inhalt bisher ebenso verschob.
- **Alternatives considered**: Stylesheets beim Wechsel mit festen Farben neu setzen – die Hervorhebungsfarbe müsste zusätzlich an jedes Kind gereicht und nach aktivem und inaktivem Fenster unterschieden werden. Zeilen beim Wechsel neu aufbauen – verliert Auswahl, Markierung und Umrandung (FR-013).

## R4 – Wechsel im laufenden Betrieb

- **Decision**: `DiskView.changeEvent` reagiert auf `PaletteChange`: neue Palette für den Zeilenbehälter, neue Schriftfarbe für die Hinweise. Alles Gezeichnete liest seine Farben beim Zeichnen aus der eigenen Palette; die Legende braucht deshalb keinen eigenen Code für den Wechsel.
- **Rationale**: Im Versuch kam je Wechsel genau ein Ereignis an, ohne Schleife durch das Setzen der Palette am Behälter. Keine Zeile wird neu gebaut, also bleibt der Zustand von selbst erhalten.
- **Wichtig**: Die Palette des Behälters wird aus einer leeren `QPalette()` mit nur den eigenen Rollen aufgebaut, nicht aus einer Kopie der bisherigen. So folgen alle anderen Rollen weiter dem System.
- **Alternatives considered**: Signal `colorSchemeChanged` – meldet eigene Farbschemata nicht und kann vor der neuen Palette eintreffen.

## R5 – Dunkle Farbwerte

- **Decision**: Werte in [contracts/graphic-colors.md](contracts/graphic-colors.md), dort mit den berechneten Kontrasten. Alle erfüllen FR-010 und FR-011.
- **Rationale**: Neutrale Grautöne passen zu den üblichen dunklen Designs. Die Obergrenze der Schraffuren setzt die Schrift, die über ihnen steht (mindestens 3:1). Knappster Wert ist Schrift auf der Schraffur „Nicht genutzt“ mit 3,03:1.
- **Laufwerkssymbol**: Farben unverändert; der graue Körper `#b4b4b4` hebt sich auch vom dunklen Infofeld ab.
- **Offen für den Handtest**: Der Entwickler beurteilt die Farben; Änderungen betreffen nur `DARK`, die Kontrasttests sichern sie ab.

## R6 – Nachweis „hell unverändert“ (FR-014, SC-003)

- **Decision**: Zwei Mittel. (1) Vor der ersten Codeänderung werden mit einem Hilfsskript Referenzbilder außerhalb des Repos erzeugt und nach der Umsetzung pixelweise verglichen. (2) Dauerhaft hält ein Test alle Werte von `LIGHT` als Literale fest; die vorhandenen Pixeltests bleiben inhaltlich bestehen.
- **Rationale**: Eingecheckte Bilder hingen von Schriftarten und Betriebssystem ab und scheiterten auf den GitHub-Runnern.

## R7 – Analyse-Log

- **Decision**: Nicht betroffen (FR-016). Auswertung, Hinweise und Glossar ändern sich nicht; `tests/snapshots/analysis_log-*.json` bleiben unverändert.
