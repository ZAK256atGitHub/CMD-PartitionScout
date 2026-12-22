# Quickstart: App-Symbol prüfen

```bash
python -m tools.app_icon                 # schreibt neun PNGs, < 10 s
python -m pytest -q tests/test_app_icon.py tests/test_about_dialog.py
python -m tools.check                    # alles grün
```

Gegenproben (danach zurücksetzen):

- `src/cmd_partitionscout/icons/app-icon-48.png` löschen → Test nennt die fehlende Datei.
- In `app-icon.svg` die Farbe der Nabe (`r="56"`, `#B2B2B2`) auf `#000000` ändern, ohne neu zu erzeugen → Farbtests und Aktualitätstests 32–512 rot.
- In `app-icon-16.svg` ein einzelnes Pixel umfärben, ohne neu zu erzeugen → Aktualitätstest 16 rot.

Sichtprüfung:

1. `cmd-partitionscout` unter XFCE starten: Symbol in Titelleiste und Taskleiste.
2. „Hilfe“ → „Über CMD PartitionScout“: Symbol (64 px) links neben dem Namen; „Kopieren“ liefert denselben Text wie vorher.
3. Vorschaubogen 16–64 px auf hellem und dunklem Grund (Werkzeug aus den Entwürfen) – bei 16 px Lampe, Lichtstrahl und Scheibe mit gelbem Sektor erkennbar.
