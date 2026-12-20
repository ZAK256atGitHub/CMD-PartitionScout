# Quickstart: Fenstergrößen-Fix

## Voraussetzungen

```bash
cd <Projektordner>
source .venv/bin/activate
```

## Automatische Prüfung

```bash
QT_QPA_PLATFORM=offscreen pytest -q tests/test_disk_view.py tests/test_main_window.py
```

## Fenstergrößenprüfung

1. Anwendung starten und Anfangsgröße erfassen.
2. Eine DHD-Datei öffnen.
3. Fenstergröße erneut erfassen und mit dem Anfangswert vergleichen.
4. Datei schließen und erneut vergleichen.
5. Mindestens zehn vollständige Öffnen-/Schließen-Zyklen durchführen.
6. Nach jedem Zyklus Breite und Höhe vergleichen.

## Platzhalterprüfung

1. Sehr kleine Datei öffnen.
2. Prüfen, dass der Platzhalter sichtbar ist und nicht größer als die verfügbare Fläche.
3. Sehr große Datei öffnen.
4. Prüfen, dass kein Platzhalterteil außerhalb des sichtbaren Bereichs liegt.
5. Fenster auf eine kleine Breite verkleinern und erneut prüfen.

## Proportionstest

1. Modellierte Größen `1 GB` und `2 GB` prüfen.
2. Größter Platzhalter bleibt 100 Prozent.
3. Kleinere Datei bleibt 50 Prozent relativ zum Maximum.
4. Bei identischen Größen bleiben beide Platzhalter gleich breit.

## Regression

- Bestehende Datenträgerdarstellung bleibt erhalten.
- Keine Partitionen, Volumes oder Dateisystemtexte erscheinen.
- Öffnen, Schließen und Sperren funktionieren unverändert.

## Erfolgskriterien

- Keine Fenstergrößenänderung durch Dateioperationen.
- Keine horizontale Layoutüberschreitung.
- Relative Datenträgerproportionen bleiben korrekt.
- Die Lösung bleibt bei wiederholten Zyklen stabil.
