# Quickstart: Partitionstabelle an Referenz angleichen

## Voraussetzungen

- Virtuelle Umgebung `.venv` mit installiertem Projekt: `.venv/bin/pip install -e .[dev]`
- `test_data/drive56.dhd` und die Referenzbilder `test_data/*.png` sind im Repository vorhanden.
- `test_data/empty_x64sc_.dhd` ist nicht versioniert. Für den Test mit der echten Datei und für die manuelle Prüfung muss sie lokal vorhanden sein. Ohne sie wird dieser Test übersprungen.

## Automatisierte Prüfung

```bash
.venv/bin/python -m pytest
```

Erwartet: Alle Tests sind grün, darunter:

- Regressionstest `drive56.dhd`: Nummern `[0, 1]`, Namen `SYSTEM`, `NATIVE#01`.
- Regressionstest `empty_x64sc_.dhd` (nur wenn die Datei lokal vorhanden ist, sonst SKIPPED): Nummern `[0, 1, 2, 3]`, Namen `SYSTEM`, `65280`, `2`, `1581`, Typen Systempartition, Native, Native, 1581. Partition 3 ist als hinter dem Dateiende markiert, und eine WARNING enthält „Dateiende“.
- Synthetischer Test (läuft immer): Ein gekürztes Image mit der Struktur von `empty_x64sc_.dhd` liefert die Nummern 0–3. Slot 3 wird übernommen statt verworfen und ist als hinter dem Dateiende markiert.
- View-Test: Spalte 0 zeigt `partition_number`, nicht `partition_id`.

## Manuelle Prüfung gegen die Referenz

1. `.venv/bin/cmd-partitionscout` starten.
2. *Datei → Öffnen* → `test_data/drive56.dhd`. Die Tabelle entspricht `test_data/drive56.png`: Zeilen `0 SYSTEM Systempartition` und `1 NATIVE#01 Native`.
3. *Datei → Öffnen* → `test_data/empty_x64sc_.dhd`. Die Tabelle entspricht `test_data/empty_x64sc_.png`: Zeilen `0 SYSTEM`, `1 65280 Native`, `2 2 Native` und `3 1581 1581`.
4. In der Konsole bzw. im Log erscheint eine Warnung zu Partition 3 und dem Dateiende.
