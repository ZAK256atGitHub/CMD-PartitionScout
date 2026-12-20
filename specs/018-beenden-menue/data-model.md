# Data Model: Menüeintrag „Beenden“ beendet die Anwendung

Das Feature führt keine neuen Daten ein. Betroffen ist nur der Zustand der Anwendung beim Beenden.

## Zustandsübergang

| Ausgangszustand | Auslöser | Ablauf | Endzustand |
|-----------------|----------|--------|------------|
| Keine Datei geöffnet | „Datei → Beenden“ | Hauptfenster schließen | Anwendung beendet, Exit-Code 0 |
| Projektdatei geöffnet (gesperrt) | „Datei → Beenden“ | Hauptfenster schließen → Sperre der Datei und ihrer LUN-Dateien freigeben | Anwendung beendet, Exit-Code 0, Datei frei |

Der Ablauf ist identisch mit dem Schließen über die Titelleiste (Spec 003).
