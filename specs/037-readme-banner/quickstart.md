# Quickstart: Banner prüfen

```bash
python -m tools.banner                   # schreibt drei PNG nach docs/images/, < 10 s
python -m pytest -q tests/test_banner.py
python -m tools.check                    # alles grün
```

Gegenproben (danach zurücksetzen):

- `docs/images/banner-de.png` löschen → Test nennt die Datei und `python -m tools.banner`.
- Erste Zeile von `README.md` entfernen → Einbindungstest rot.
- Im Werkzeug den Schriftnamen auf eine nicht installierte Schrift ändern → Befehl bricht mit Meldung ab, Exit-Code 1.

Sichtprüfung:

1. `README.md` und `README.de.md` in der Markdown-Vorschau: Banner ganz oben, Sprachumschaltung darunter funktioniert.
2. Bilder mit dem gewählten Entwurf vergleichen (`r2-banner-de.png`, `r2-banner-en.png`, `r2-social-preview.png` im Scratchpad).
3. Nach dem nächsten Senden: Banner auf GitHub im hellen und dunklen Design ansehen; Vorschaubild in den Repo-Einstellungen unter „Social preview“ hochladen.
