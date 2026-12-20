# Contract: Mehrdatenträger-Ansicht

## ProjectFileManager

- `open(path) -> LockResult`: prüft `.dhd`, sucht LUN-Dateien (`find_lun_files`), sperrt alle; schlägt eine Sperre fehl, werden alle in diesem Versuch gesetzten Sperren freigegeben, der vorherige Zustand bleibt, `failed_path` nennt die Datei.
- `current_files: tuple[LunFile, ...]` – die gesperrten Dateien (leer ohne geöffnete Datei).
- `close()` gibt alle Sperren frei.

## DiskView

- Enthält eine vertikale `QScrollArea`; horizontale Scrollleiste immer aus.
- Je Zeile Infobereich mit Labels: `Datenträger N` (fett), `ID x · LUN y`, Dateiname (elidiert), Größe bzw. `Datei fehlt` / `Datei fehlt – Größe unbekannt`, je Hinweis `⚠ <Kurztext>`. Tooltip des Infobereichs: alle Langtexte (leer ohne Hinweise).
- Balkenbreite proportional zu `display_size_bytes` relativ zum Maximum.
- `ensure_key_visible(key)`: scrollt zur ersten Zeile, deren Balken den Key enthält.
- Marker nur, wenn `VirtualDisk.cmd_hd_result` gesetzt ist (nur Datenträger 0).

## PartitionBarWidget

- `MISSING_KIND`: Grundfarbe `#fbe3e3`, rote Diagonalschraffur `#d00000`; Beschriftung „Nicht vorhanden“ + Größe; auswählbar.
- `OVERLAP_KIND`: Grundfarbe `#ffe9b3`, Beschriftung „Überlappt“; auswählbar; Tooltip nennt den nächsten Datenträger nicht zwingend, aber Start/Größe.
- Partitionsteil mit `missing_from_blocks`: ab dem entsprechenden Pixel (proportional im Block) rote Schraffur über der Typfarbe; ⚠ in Zeile 1.
- Beschriftung Zeile 1: `[⚠ ]P: NAME`, Zeile 2: `Typ`, Zeile 3: `Größe[ (Teil x/n)]`.
- Tooltip Partitionsteil: wie bisher + bei n > 1 „Teil x von n – Datenträger a, b“ und „Gesamtgröße …“; bei Überlagerung „Nicht vorhanden ab Block … (… Blöcke)“.
- Legende: zusätzlich „Nicht vorhanden“ (11 Einträge).

## PartitionTableView

- Spalten: `Volume`, `Layout`, `Partitions-ID`, `Name`, `Typ`, `Startposition`, `Größe`, `Systempartition`.
- `set_partitions(partitions, volume_info=None)`.

## MainWindow

- Öffnen: `ProjectFileManager.open` → Analyse der `.dhd` → `read_drive_map` → `build_disk_layouts` → `read_partition_table(available_end_bytes)` → Segmente → `DiskView.set_disks`.
- Meldung bei gesperrter/unlesbarer LUN-Datei: „Die Datei <Name> wird bereits von einem anderen Prozess gesperrt.“ bzw. „Die Datei <Name> kann nicht geöffnet werden.“
- Tabellenauswahl → `disk_view.select_key` + `disk_view.ensure_key_visible`.
