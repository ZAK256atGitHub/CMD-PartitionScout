# Quickstart: CMD-HD-Signatur

## Voraussetzungen

```bash
cd <Projektordner>
source .venv/bin/activate
```

## Automatische Prüfung

```bash
QT_QPA_PLATFORM=offscreen pytest -q tests/test_dhd_analysis.py tests/test_disk_view.py tests/test_main_window.py
```

## ROM-Suchtests

1. Datei mit Signatur bei Byte `0x5F0` erstellen.
2. Signatur exakt finden und `0x5F0` als Offset prüfen.
3. Datei mit falscher Signatur bei `0x5F0` und gültiger Signatur beim nächsten Kandidaten erstellen.
4. Prüfen, dass `X` um 128 Blöcke erhöht wurde.
5. Datei ohne vollständige Signatur am Dateiende prüfen.
6. Beschädigte oder zu kleine Datei prüfen.

## Line Mark Tests

1. Datei mit bekannter Größe und Offset bei 25 Prozent öffnen.
2. Prüfen, dass die rote Linie bei 25 Prozent der Grafikfläche steht.
3. Offset bei 50 Prozent prüfen.
4. Fenster vergrößern und verkleinern und relative Linie neu prüfen.
5. Ohne Treffer prüfen, dass keine rote Linie sichtbar ist.

## Regression

- Bestehende Datenträgerdarstellung bleibt sichtbar.
- Öffnen, Schließen, Sperre und Fenstergröße bleiben unverändert.
- Keine Partitionen oder Dateiinhalte werden angezeigt.

## Erfolgskriterien

- Exakte ROM-Kandidatensequenz.
- Exakte 16-Byte-Signatur.
- Intern gespeicherter absoluter Offset.
- Proportionale rote Linie.
- Keine Linie bei Fehlern.
