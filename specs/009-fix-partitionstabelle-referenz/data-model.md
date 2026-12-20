# Data Model: Partitionstabelle an Referenz angleichen

## PartitionEntry (geändert)

| Feld | Typ | Änderung | Bedeutung |
|------|-----|----------|-----------|
| `partition_id` | int | unverändert | Interne, eindeutige ID (ab 1). Wird nur noch als interne Referenz genutzt, nicht mehr angezeigt. |
| `order` | int | unverändert | Reihenfolge der gültigen Einträge in der Tabelle. |
| `partition_number` | int | **jetzt angezeigt** | Tabellenposition = Sektorindex × 8 + Slot, ab 0. |
| `is_system_partition` | bool | unverändert | |
| `partition_type` | int | unverändert | |
| `partition_type_name` | str | unverändert | |
| `partition_name` | str | unverändert | |
| `start_scsi_blocks` | int | unverändert | Wert aus der Tabelle, wird nicht gekürzt. |
| `size_scsi_blocks` | int | unverändert | Wert aus der Tabelle, wird nicht gekürzt. |
| `raw_data` | bytes | unverändert | |
| `extends_beyond_file_end` | bool | **neu**, Default `False` | `True`, wenn `(start + size) × 512 > Dateigröße`. |

Das neue Feld steht am Ende und hat einen Default. Dadurch bleiben bestehende Konstruktoraufrufe, etwa in Tests, gültig.

## Validierungsregeln beim Einlesen

| Regel | Vorher | Nachher |
|-------|--------|---------|
| Typ 0x00 → Eintrag überspringen | ja | ja |
| Systemtyp nur in Slot 0 und am CMD-HD-Start | ja | ja |
| Datenbereich hinter Dateiende → verwerfen | **ja** | **nein**: Eintrag übernehmen, Flag setzen, Warnung protokollieren |
| Tabellensektor hinter Dateiende → `unexpected_end_of_file` | ja | ja |
| Schleife oder ungültiger Link → `invalid_chain` | ja | ja |
| Überlappung → Warnung | mit `partition_id` | mit `partition_number` |

## Referenzdatensätze

| Datei | Nummer | Name | Typname | Start | Größe | hinter Dateiende |
|-------|--------|------|---------|-------|-------|------------------|
| `drive56.dhd` | 0 | SYSTEM | Systempartition | 384 | 144 | nein |
| `drive56.dhd` | 1 | NATIVE#01 | Native | 528 | 7664 | nein |
| `empty_x64sc_.dhd` | 0 | SYSTEM | Systempartition | 384 | 144 | nein |
| `empty_x64sc_.dhd` | 1 | 65280 | Native | 528 | 32640 | nein |
| `empty_x64sc_.dhd` | 2 | 2 | Native | 33168 | 32640 | nein |
| `empty_x64sc_.dhd` | 3 | 1581 | 1581 | 65808 | 1600 | **ja** |
