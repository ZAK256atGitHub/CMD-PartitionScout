# Quickstart: Projektdatei öffnen und schließen

## Voraussetzungen

```bash
cd <Projektordner>
source .venv/bin/activate
```

## Automatische Prüfung

```bash
QT_QPA_PLATFORM=offscreen pytest -q tests/test_main_window.py tests/test_project_file.py
```

## Testfälle

1. Anwendung ohne Datei starten und prüfen, ob die Titelleiste `CMD PartitionScout` enthält.
2. `Datei > Öffnen` wählen und den Filter auf `.dhd` prüfen.
3. Eine temporäre `.dhd`-Datei auswählen und prüfen, ob der vollständige Pfad in der Titelleiste steht.
4. Einen zweiten Prozess prüfen, der die Datei nicht sperrfrei öffnen kann.
5. `Datei > Schließen` wählen und prüfen, ob Sperre und Dateipfad entfernt sind.
6. Eine zweite `.dhd`-Datei auswählen und prüfen, dass die erste Sperre freigegeben und nur die zweite gesperrt wird.
7. Abbruch, fehlende Datei, Konflikt und nicht öffnbare Datei prüfen; der bisherige Zustand muss unverändert bleiben.

## Manuelle Desktop-Prüfung

1. Die Anwendung starten.
2. `Datei > Öffnen` auswählen und eine `.dhd`-Datei bestätigen.
3. Prüfen, ob die Titelleiste den vollständigen Pfad enthält.
4. Aus einem anderen Prozess versuchen, dieselbe Datei exklusiv zu sperren beziehungsweise zu öffnen.
5. `Datei > Schließen` auswählen.
6. Prüfen, ob die Datei wieder gesperrtfrei ist und die Titelleiste nur `CMD PartitionScout` enthält.

## Erfolgskriterien

- Keine Dateioperation liest oder verändert den Inhalt.
- Nur `.dhd`-Dateien können ausgewählt werden.
- Nur eine Projektdatei ist gleichzeitig gesperrt.
- Fehler führen nicht zu Titel- oder Sperränderungen.
- Bestehendes Hauptfensterverhalten bleibt erhalten.
