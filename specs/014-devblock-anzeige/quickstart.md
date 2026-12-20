# Quickstart: DevBlock-Anzeige prüfen

## Voraussetzungen

- `.venv` mit PySide6 und pytest (wie bisher)
- Testdateien `test_data/drive56.dhd`, `test_data/empty_x64sc_.dhd`, optional der Ordner `test_data/drive56/` (alle 56 Dateien)

## Automatische Tests

```bash
QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest -q
```

Erwartet: alle Tests grün, darunter die neuen Tests `tests/test_dev_block.py` (Dekodierung, Statusregeln, Abdeckung jedes Bytes) und `tests/test_dev_block_view.py` (56 Zeilen, Hervorhebung, Signale), dazu die Erweiterungen in `tests/test_main_window.py` und `tests/test_disk_view.py`.

## Manuelle Prüfung

```bash
.venv/bin/python -m cmd_partitionscout
```

1. `test_data/drive56.dhd` öffnen und den Tab „DevBlock“ wählen.
   - Feldliste: OS 0 – HD-DOS „1.92“ / „03/22/96“, OS 1 – GEOS-OS „2.00“, OS 2/3 „leer“; Geräteadresse 10, Standardpartition 1, Host-ID-Maske „ID 7“, Signatur „gültig“.
   - Laufwerksliste: 56 Zeilen; Slot 55 „Endmarke“, Start 3160064; ohne LUN-Dateien die Slots 1–54 „Datei fehlt“ (rot).
2. Slot 1 wählen → im Hex-Dump sind $0501, $0539, $0571, $05A9 hervorgehoben; die Grafik markiert die Infobox von „Datenträger 1“ und scrollt dorthin.
3. Feld „Geräteadresse“ wählen → nur $05E1 ist hervorgehoben; die Auswahl in der Laufwerksliste ist aufgehoben.
4. Auf die Infobox von „Datenträger 3“ klicken → Slot 3 ist in der Laufwerksliste gewählt (auch, wenn gerade der Tab „Partitionen“ offen ist; der Tab bleibt).
5. Eine Partition anklicken → die Datenträgermarkierung bleibt; Escape hebt nur die Partitionsauswahl auf.
6. `test_data/empty_x64sc_.dhd` öffnen → Slot 1 „Endmarke“ mit 8388607, Slots 2–55 grau „hinter Endmarke (ignoriert)“.
7. Datei schließen → der Tab „DevBlock“ ist leer.
8. Eine Datei ohne CMD-HD-Signatur öffnen (z. B. eine leere `.dhd`) → im Tab steht „Kein CMD-HD-Konfigurationsblock gefunden“.

Details: [contracts/dev-block.md](contracts/dev-block.md), [contracts/dev-block-view.md](contracts/dev-block-view.md), [data-model.md](data-model.md).
