# Quickstart: CMD-HD-Images mit weiteren SCSI-LUN-Dateien

## Voraussetzungen

```bash
source .venv/bin/activate
python -m pip install -e ".[dev]"
```

Optional: `test_data/drive56/` (ca. 1,6 GB, nicht versioniert) und `test_data/empty_x64sc_.dhd`.

## Automatische Tests

```bash
pytest
```

Erwartung: alle Tests grün; Tests mit `test_data/drive56/` bzw. `empty_x64sc_.dhd` werden übersprungen, wenn die Dateien fehlen. Die Fachlogik ist in `tests/test_disk_set.py` abgedeckt (siehe [contracts/disk-set.md](contracts/disk-set.md)).

## Manuelle Prüfung

1. `cmd-partitionscout` starten, `test_data/drive56/drive56.dhd` öffnen.
   - 56 Zeilen, Datenträger 0 = `drive56.dhd` oben, danach `drive56.s01` … `drive56.s67`.
   - Zeile 55 (ID 6 · LUN 7) zeigt „⚠ nicht in Laufwerkstabelle“.
   - Partitionen nur auf Datenträger 0; Tabelle: „Datenträger 0 Partition 0/1“, „Einfach“.
   - Alle anderen Balken „Nicht zugeordnet“; Scrollleiste vorhanden, Tabelle und Legende bleiben stehen.
2. `test_data/drive56.dhd` öffnen: 55 Zeilen, 54 davon „Datei fehlt“ mit rot schraffiertem „Nicht vorhanden“-Balken; die letzte (ID 6 · LUN 6) „Datei fehlt – Größe unbekannt“ ohne Balken.
3. `test_data/empty_x64sc_.dhd` öffnen: Partition 3 reicht bis zu ihrem Ende laut Tabelle, der Teil hinter dem Dateiende ist rot schraffiert, „⚠“ in der Beschriftung.
4. Eine LUN-Datei mit `flock` von einem anderen Prozess sperren und die `.dhd` öffnen: Meldung mit Dateiname, nichts geöffnet.
5. In der Tabelle eine Partition wählen, deren Zeile außerhalb des sichtbaren Bereichs liegt: Ansicht scrollt dorthin (synthetisches Set mit Partition auf späterem Datenträger).
