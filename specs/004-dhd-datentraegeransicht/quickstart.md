# Quickstart: DHD-Datenträgeransicht

## Voraussetzungen

```bash
cd <Projektordner>
source .venv/bin/activate
```

## Automatische Prüfung

```bash
QT_QPA_PLATFORM=offscreen pytest -q tests/test_disk_view.py tests/test_main_window.py
```

## UI-Prüfungen

1. Die Anwendung ohne offene Datei starten.
2. Prüfen, dass keine Datenträgerzeile sichtbar ist.
3. Eine kleine DHD-Datei öffnen.
4. Prüfen, dass genau eine Zeile mit `Datenträger 0` erscheint.
5. Die angezeigte Dateigröße mit der tatsächlichen Dateigröße vergleichen.
6. Prüfen, dass genau ein neutraler Platzhalterbereich rechts sichtbar ist.
7. Die Fenstergröße ändern und prüfen, dass die Platzhalterbreite neu berechnet wird.
8. Die Datei schließen und prüfen, dass die gesamte Datenträgerdarstellung verschwindet.

## Proportionalität

A pure layout test should verify:

- `1000` Bytes / `1000` Bytes -> `1.0` relative width.
- `500` Bytes / `1000` Bytes -> `0.5` relative width.
- `0` Bytes -> `0.0` relative width.
- Window resize changes pixel width while relative ratio remains unchanged.

## Erweiterungstest

The data model should accept at least two `VirtualDisk` objects in memory and expose them in list order, even though the current UI only renders the currently open disk.

## Erfolgskriterien

- Keine Darstellung ohne offene Datei.
- Genau eine Datenträgerzeile nach dem Öffnen.
- `Datenträger 0` und tatsächliche Dateigröße sichtbar.
- Platzhalter ohne Partitionen- oder Dateisystemtexte.
- Responsive proportional scaling.
- Closing removes the row completely.
