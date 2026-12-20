# Quickstart: CMD-HD-Partitions-Tabelle

## Voraussetzungen

```bash
cd <Projektordner>
source .venv/bin/activate
```

## Automatische Prüfung

```bash
QT_QPA_PLATFORM=offscreen pytest -q tests/test_partition_table_view.py tests/test_main_window.py
```

## Tabellenprüfungen

1. Ohne Partitionstabelle starten und prüfen, dass die Tabelle leer ist.
2. Eine DHD-Datei mit gültigen Partitionen öffnen.
3. Prüfen, dass die Tabelle oberhalb der Datenträgeransicht steht.
4. Prüfen, dass alle sechs Spalten vorhanden sind.
5. Prüfen, dass die Zeilen in der Partitionsreihenfolge stehen.
6. Prüfen, dass die Systempartition als `Ja - System` gekennzeichnet ist.
7. Prüfen, dass andere Zeilen `Nein` zeigen.
8. Prüfen, dass Zellen nicht editierbar sind.
9. Prüfen, dass keine Auswahl-, Sortier-, Kontext- oder Filteraktion sichtbar ist.

## Aktualisierung

1. Eine Datei mit Partitionen öffnen.
2. Die Tabelle prüfen.
3. Die Datei schließen und prüfen, dass alle Zeilen verschwinden.
4. Eine andere Datei öffnen und prüfen, dass alte Zeilen vollständig ersetzt werden.

## Fehlerprüfung

- Keine gültige Tabelle: leere Tabelle.
- Ungültige Einträge: keine Zeilen für ungültige Einträge.
- Beschädigte Daten: Anwendung und bestehende Datenträgeransicht bleiben stabil.

## Erfolgskriterien

- Alle gültigen Partitionen werden angezeigt.
- Keine automatische Sortierung erfolgt.
- Keine Auswahl oder Bearbeitung erfolgt.
- Systempartition wird textlich und eindeutig markiert.
- Datenträgerdarstellung bleibt unverändert.
