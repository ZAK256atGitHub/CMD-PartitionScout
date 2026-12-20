# Quickstart: Ende der Laufwerkstabelle und „Nicht gespeichert“

## Automatische Tests

```bash
.venv/bin/python -m pytest -q
```

Neue und angepasste Tests: `tests/test_disk_set.py`, `tests/test_partition_layout.py`, `tests/test_partition_bar.py`, `tests/test_main_window.py`.

## Manuelle Prüfung

```bash
.venv/bin/cmd-partitionscout
```

1. **`test_data/drive56.dhd`** (ohne LUN-Dateien daneben) öffnen → 55 Zeilen; die letzte (ID 6 · LUN 6, „Datei fehlt“) hat einen roten Balken mit 112640 Blöcken (55 MB), kein „Größe unbekannt“ (SC-001).
2. **`test_data/drive56/drive56.dhd`** (falls vorhanden) → 56 Zeilen, `drive56.s67` mit „⚠ nicht in Laufwerkstabelle“ (ohne Erwähnung einer 55-Geräte-Grenze), nirgends „Nicht gespeichert“ (SC-002).
3. **`test_data/empty_x64sc_.dhd`** → hinter den Partitionen ein grau schraffierter Block „≈ Nicht gespeichert“ mit etwa einem Viertel der Balkenbreite; Tooltip mit 8321199 Blöcken und „verkürzt dargestellt“; Partition 3 mit „⚠“, ihr rechter Teil grau überlagert (SC-003). Die Legende enthält „Nicht gespeichert“.
4. Klick auf „Nicht gespeichert“ → nur dieser Block ist markiert, keine Tabellenzeile.
