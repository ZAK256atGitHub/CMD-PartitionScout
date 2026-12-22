# Contract: Banner und Vorschaubild

## Dateien (`docs/images/`)

| Datei | Maße | Inhalt |
|---|---|---|
| `banner-en.png` | 1280×320, RGBA | Anordnung `row`, Slogan „Brings light into the dark.“ |
| `banner-de.png` | 1280×320, RGBA | Anordnung `row`, Slogan „Bringt Licht ins Dunkel.“ |
| `social-preview.png` | 1280×640, RGBA, < 1 MB | Anordnung `stacked`, englischer Slogan |

Ecken außerhalb der abgerundeten Karte: Alpha 0.

## Modul `tools.banner_font`

- `GLYPHS: dict[str, tuple[str, ...]]` – je Zeichen 7 oder 9 Zeilen aus `#`/`.`, 5 Spalten
- `ADVANCE = 6`
- `cells(text) -> list[tuple[int, int]]` – (Spalte, Zeile) aller gesetzten Zellen, Zeile 0 oben; `ValueError` mit dem Zeichen, wenn eine Glyphe fehlt
- `text_width(text) -> int` – Breite in Zellen

## Entwicklerbefehl `python -m tools.banner`

- schreibt die drei Dateien; je Datei eine Zeile „geschrieben: …“; Exit-Code 0
- fehlt die Schrift „Noto Sans“ oder ein Zeichen in der Pixelschrift: Meldung auf stderr, Exit-Code 1, keine Datei geschrieben
- `BANNERS`: Tabelle Dateiname → (Breite, Höhe, Slogan, Anordnung)
- `render(width, height, slogan, layout) -> QImage` für Werkzeug und Test

## README

- `README.md` Zeile 1: `![CMD PartitionScout – Brings light into the dark.](docs/images/banner-en.png)`
- `README.de.md` Zeile 1: `![CMD PartitionScout – Bringt Licht ins Dunkel.](docs/images/banner-de.png)`
