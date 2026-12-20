# Quickstart: Lesbare Tooltips der Partitionsblöcke

## Automatisiert

```bash
.venv/bin/python -m pytest tests/test_partition_bar.py -q
.venv/bin/python -m pytest -q
```

Erwartung: Alle Tests grün, darunter die neuen Tooltip-Tests (Hintergrund = Systemfarbe `ToolTipBase`, Kontrast ≥ 4,5:1).

## Manuell

1. Anwendung starten, Projekt mit `test_data/drive56.dhd` öffnen.
2. Maus über den Block „NATIVE#01“ halten → Tooltip mit Name, Typ, Start, Größe ist gut lesbar (Standard-Tooltip-Farben des Systems).
3. Maus über einen Bereich „Nicht zugeordnet“ halten → ebenfalls lesbar.
4. Mit `empty_x64sc_.dhd` (falls vorhanden) über Partition „1581“ halten → Warnzeile „⚠ Reicht über das Dateiende hinaus“ lesbar.
5. Sichtprüfung: grauer Datenträgerblock, Rahmen, Partitionsfarben, Auswahl und roter Marker sehen aus wie vorher.
