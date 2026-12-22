# Data Model: README-Banner und Vorschaubild

Keine Datenstrukturen der Auswertung. Beteiligt:

- **Bild** (`docs/images/<name>.png`): Name, Maße, Slogan, Anordnung (`row` oder `stacked`) laut `BANNERS` in `tools/banner.py`; abgeleitet aus App-Symbol, Pixelschrift, Slogan-Schrift und Partitionsfarben; eingecheckt.
- **Glyphe** (`tools/banner_font.GLYPHS`): Zeichen → 7 Zeilen (9 mit Unterlänge) zu 5 Spalten; muss jedes Zeichen der Wortmarke abdecken.
- **Partitionsfarben**: `PARTITION_TYPE_COLORS` aus `cmd_partitionscout.partition_layout` (einzige Quelle).

Aufbau und Schnittstellen: [contracts/banner.md](contracts/banner.md).
