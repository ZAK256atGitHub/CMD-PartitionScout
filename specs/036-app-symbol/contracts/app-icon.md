# Contract: App-Symbol

## Dateien (Paket `cmd_partitionscout/icons/`)

| Datei | Inhalt |
|---|---|
| `app-icon.svg` | Motiv E2, `viewBox="0 0 512 512"`, Quelle für 32–512 px; nur die Farben aus FR-001, alle davon |
| `app-icon-<n>.svg` | n ∈ {16, 22, 24}: Pixel-Fassung, `viewBox="0 0 n n"`, nur ganzzahlige Rechtecke, Farben aus FR-001 (R8) |
| `app-icon-<n>.png` | n ∈ {16, 22, 24, 32, 48, 64, 128, 256, 512}; n×n, RGBA, aus `source_svg(n)` erzeugt |

## Modul `cmd_partitionscout.app_icon`

- `ICON_SIZES: tuple[int, ...] = (16, 22, 24, 32, 48, 64, 128, 256, 512)`
- `DESKTOP_FILE_NAME = "cmd-partitionscout"`
- `icon_dir() -> Traversable` – Ordner `icons` im Paket
- `app_icon() -> QIcon` – alle vorhandenen PNGs; leer, wenn keine da sind
- `configure_application(app: QApplication) -> None` – setzt Fenstersymbol und Desktop-Namen

## Entwicklerbefehl `python -m tools.app_icon`

- schreibt alle neun PNGs neu aus ihrer jeweiligen SVG; Ausgabe je Datei eine Zeile „geschrieben: …“; Exit-Code 0
- `source_svg(size, source_dir=ICON_DIR) -> Path`: Pixel-Fassung, falls vorhanden, sonst `app-icon.svg`
- `render(svg_path, size) -> QImage` und `write_pngs(folder, source_dir=ICON_DIR) -> list[Path]` für den Test

## „Über“-Fenster

- `AboutDialog.icon_label`: 64 px, links neben `name_label`; ausgeblendet bei leerem Icon
- Kopiertext (`copy_text`) unverändert
