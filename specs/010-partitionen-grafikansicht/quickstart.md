# Quickstart: Partitionen in der grafischen Datenträgerdarstellung

## Voraussetzungen

```bash
source .venv/bin/activate
python -m pip install -e ".[dev]"
```

## Automatisierte Prüfung

```bash
QT_QPA_PLATFORM=offscreen pytest tests/test_partition_layout.py tests/test_partition_bar.py tests/test_main_window.py tests/test_partition_table_view.py
pytest
```

## Manuelle Prüfung

1. `cmd-partitionscout` starten → keine Legende, kein Balken.
2. `test_data/drive56.dhd` öffnen:
   - Balken: schmaler „Nicht zugeordnet“-Block vorne (384 Blöcke), Block „0: SYSTEM“ (Systemfarbe, Mindestbreite), großer Block „1: NATIVE#01 / Native / 3.7 MB“.
   - Roter Marker liegt im Systemblock und über den Blöcken (auch bei `empty_x64sc_.dhd`).
   - Legende mit 10 Einträgen unter der Datenträgeransicht.
3. Block NATIVE#01 anklicken → Block und Tabellenzeile 1 hervorgehoben. Tabellenzeile 0 anklicken → nur Systemblock/Zeile 0. Esc → keine Auswahl.
4. Vorderen „Nicht zugeordnet“-Block anklicken → Block hervorgehoben, Tabelle ohne Auswahl.
5. Tooltip über SYSTEM → Start 384 Blöcke, Größe 144 Blöcke (72 KB).
6. `test_data/empty_x64sc_.dhd` öffnen → Partition 3 „⚠ 3: 1581“ am rechten Rand abgeschnitten, rot gestrichelt umrandet; vorherige Auswahl ist aufgehoben.
7. Fenster verkleinern/vergrößern → Blöcke skalieren, überlappen nicht.
8. Datei schließen → Balken, Legende, Tabelle und Auswahl leer.

Details: [contracts/partition-bar.md](contracts/partition-bar.md), [contracts/selection-sync.md](contracts/selection-sync.md), [data-model.md](data-model.md).
