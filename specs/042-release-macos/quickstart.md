# Quickstart: macOS-Release prüfen (Spec 042)

## 1. Lokal unter Linux

```bash
.venv/bin/python -m tools.check
.venv/bin/python -m tools.publish check
QT_QPA_PLATFORM=offscreen .venv/bin/python -m tools.release bildschirmfotos build/screenshots
```

Erwartet: keine Funde, mindestens zehn PNG-Dateien. Linux-Probebau in einer eigenen venv: gleiche Dateinamen und Dateiliste wie vorher.

## 2. Tests unter macOS

Nach dem Senden (nur auf Wunsch): Lauf „Checks“, Jobs `check_macos (arm64)` und `check_macos (x64)` grün. Übersprungene Tests nennen einen systembedingten Grund.

## 3. Probebau

Actions → „Release“ → „Run workflow“, Feld „tag“ leer. Erwartet: acht Pakete in sechs Artefakten `release-*`, dazu `screenshots-macos-x64` und `screenshots-macos-arm64`, kein Release.

## 4. Fotos ansehen

Beide Artefakte herunterladen. Prüfen: Schrift und Umlaute, Tabellenspalten, Grafik mit Legende, dunkles Farbschema, Menüleiste und Symbol auf dem `screencapture`-Foto.

## 5. Release

Nur auf Wunsch, nach `docs/VEROEFFENTLICHEN.md`: acht Pakete, eine `SHA256SUMS`, keine Fotos.
