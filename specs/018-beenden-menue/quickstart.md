# Quickstart: Menüeintrag „Beenden“ beendet die Anwendung

## Automatische Tests

```bash
cd <Projektordner>
.venv/bin/python -m pytest -q
```

Neue und angepasste Tests in `tests/test_main_window.py` (Schnittstelle siehe [contracts/quit-action.md](contracts/quit-action.md)).

## Szenarien

1. Ohne geöffnete Datei „Beenden“ auslösen: Fenster geschlossen (US1, Szenario 1).
2. Projektdatei öffnen, „Beenden“ auslösen: Fenster geschlossen, Datei nicht mehr gesperrt (US1, Szenario 2; SC-002).
3. Unterprozess startet `main()` und löst „Beenden“ aus: Exit-Code 0, kein Timeout (FR-004, SC-001).
4. Menü `Datei` enthält weiterhin `Öffnen`, `Schließen`, `Beenden`, mit einer Trennlinie direkt vor `Beenden`; `Beenden` hat kein Tastenkürzel (FR-005, FR-007).

## Manuelle Prüfung

```bash
.venv/bin/cmd-partitionscout
```

- Menü „Datei“ öffnen: Trennlinie zwischen „Schließen“ und „Beenden“.
- „Datei → Beenden“: Anwendung schließt sofort ohne Rückfrage.
- Erneut starten, eine `.dhd`-Datei aus `test_data/` öffnen, „Datei → Beenden“, neu starten und dieselbe Datei öffnen: keine Sperr-Fehlermeldung.
