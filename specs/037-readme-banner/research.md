# Research: README-Banner und Vorschaubild

## R1 Zeichnen der Bilder

- **Decision**: `tools/banner.py` zeichnet jedes Bild mit `QPainter` in ein `QImage` (`Format_ARGB32`, transparent gefüllt): abgerundete Karte (Radius 28 px) als Clip-Pfad, diagonaler Verlauf `#05050f` → `#14134a` → `#2E2C9B`, radialer Lichtschein `#EDF171` (Alpha 70 → 0) um die Lampe, Rasterzeilen (jede 4. Zeile Schwarz mit Alpha 45), Symbol über `QSvgRenderer` aus `src/cmd_partitionscout/icons/app-icon.svg`. Zwei Anordnungen: `row` (Banner 1280×320: Symbol 220 px links, Text rechts) und `stacked` (Vorschaubild 1280×640: Symbol 260 px mittig oben, Text zentriert darunter). Maße und Farben stehen als Konstanten im Werkzeug, übernommen aus dem gewählten Entwurf (`draw2.py`).
- **Rationale**: Dasselbe Verfahren hat die vom Entwickler gewählten Entwurfsbilder erzeugt; Qt ist vorhanden, keine neue Abhängigkeit. PNG statt SVG, weil GitHub SVG-Text mit Schriften des Betrachters darstellen würde und das Vorschaubild PNG/JPG sein muss.
- **Alternatives considered**: Banner als SVG mit eingebetteter Schrift – größer, Darstellung je Browser unterschiedlich; Bildbearbeitung von Hand – verboten (FR-007).

## R2 Pixelschrift

- **Decision**: `tools/banner_font.py` enthält Glyphen 5 Spalten × 7 Zeilen (plus 2 Zeilen Unterlänge) als Zeichenketten aus `#` und `.`, nur für die Zeichen der Wortmarke und ein Leerzeichen; Vorschub 6 Spalten. `cells(text)` liefert die gesetzten Zellen; fehlt eine Glyphe, wirft es einen `ValueError`, der das Zeichen nennt (FR-009). Gezeichnet wird jede Zelle als Quadrat der Kantenlänge `k` (Banner: so groß, dass der Name in die Breite passt, höchstens 9; Vorschaubild 9), zuerst der Schatten (Schwarz Alpha 170, um `k/2 + 2` versetzt), dann die Fläche mit Farbe je Glyphenzeile linear von `#FFFFFF` (Zeile 0) nach `#706DEB` (Zeile 6).
- **Rationale**: Eigene Glyphen von Claude, kein C64-Zeichensatz (Spec FR-002); 5×7 ist eine allgemeine Rasterform und klar vom 8×8-Zeichensatz des C64 verschieden.

## R3 Slogan-Schrift

- **Decision**: Slogan in Noto Sans, Gewicht Medium, 26 pt (Banner) bzw. 30 pt (Vorschaubild), Laufweite +1 px, Farbe `#D8D8F0`. Vor dem Zeichnen prüft das Werkzeug mit `QFontDatabase.families()`, dass „Noto Sans“ installiert ist, sonst Abbruch mit Meldung und Exit-Code 1 (FR-009, kein stilles Ersetzen).
- **Rationale**: Noto Sans steht unter der SIL Open Font License, liegt auf dem Entwicklerrechner und vielen Linux-Systemen; in ein Bild gerendert wird die Schrift nicht weitergegeben.
- **Alternatives considered**: DejaVu Sans – ebenfalls frei, wirkt aber weniger modern; Slogan auch in Pixelschrift – vom Entwickler mit dem C64-Entwurf verworfen.

## R4 Partitionsbalken

- **Decision**: 10 Segmente mit festen Breitenanteilen `[3, 9, 5, 4, 7, 3, 6, 5, 8, 4]`, 4 px Abstand, 12 px hoch, so breit wie die Wortmarke; Farben reihum aus `cmd_partitionscout.partition_layout.PARTITION_TYPE_COLORS` (Reihenfolge des Wörterbuchs).
- **Rationale**: Eine Quelle für die Farben (FR-004); ändert sich die Laufwerksgrafik, zieht das Banner beim nächsten Erzeugen nach.

## R5 Einbindung in die README

- **Decision**: Erste Zeile von `README.md`: `![CMD PartitionScout – Brings light into the dark.](docs/images/banner-en.png)`, von `README.de.md`: `![CMD PartitionScout – Bringt Licht ins Dunkel.](docs/images/banner-de.png)`; darunter eine Leerzeile, dann wie bisher Überschrift und Sprachumschaltung.
- **Rationale**: Markdown-Bild mit relativem Pfad funktioniert auf GitHub und in der lokalen Vorschau; die Überschrift bleibt für Screenreader und Suche erhalten. Kein Test oder Werkzeug hängt vom ersten Zeichen der README ab (geprüft).

## R6 Tests

- **Decision**: `tests/test_banner.py` prüft: die drei PNG existieren mit 1280×320 bzw. 1280×640 und Alphakanal (durchsichtige Ecke: Pixel (0,0) hat Alpha 0); Vorschaubild < 1 MB; erste nicht leere Zeile jeder README ist die Bildeinbindung aus R5; `banner_font` kennt alle Zeichen von „CMD PartitionScout“ und wirft bei einem unbekannten Zeichen einen Fehler mit dem Zeichen; das Werkzeug bricht bei fehlender Schrift mit Exit-Code 1 ab (Schriftname per monkeypatch auf einen nicht vorhandenen gesetzt). Kein Pixelvergleich.
- **Rationale**: Spec-Annahme (Schriftglättung je Rechner); der CI-Lauf muss die Schrift nicht haben, weil er nicht rendert.

## R7 Herkunftsvermerk

- **Decision**: README (Lizenzabschnitt, beide Sprachen): Satz zum App-Symbol erweitert um Banner und Vorschaubild (`docs/images/banner-*.png`, `social-preview.png`). `LICENSE` und die Kopie `licenses/MIT.txt` (muss gleich bleiben, Test aus Spec 032) erhalten denselben Zusatz.

## R8 Analyse-Log

- **Decision**: nicht betroffen; die App ändert sich nicht.
