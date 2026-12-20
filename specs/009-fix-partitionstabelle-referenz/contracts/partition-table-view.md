# UI Contract: CMD-HD-Partitions-Tabelle (Änderung zu Spec 008)

Dieser Vertrag gilt zusätzlich zu `specs/008-partitions-tabellenansicht/contracts/partition-table-view.md`. Wo sich beide widersprechen, gilt dieser.

## Columns

Spalten und Reihenfolge bleiben unverändert: `Partitions-ID`, `Name`, `Typ`, `Startposition`, `Größe`, `Systempartition`.

## Partitions-ID Contract (geändert)

- Die Spalte `Partitions-ID` zeigt `PartitionEntry.partition_number` als Dezimalzahl.
- Die Systempartition zeigt `0`.
- Nach gelöschten Einträgen entstehen Lücken in der Nummerierung, z. B. `0`, `3`.
- Jedes Item trägt weiterhin `partition_id` als `Qt.ItemDataRole.UserRole`.

## Row Contract (geändert)

- Jede Partition, die die Einleseregeln erfüllt, erzeugt eine Zeile. Das gilt auch, wenn `extends_beyond_file_end` gesetzt ist.
- Partitionen hinter dem Dateiende haben in der Tabelle keine eigene Kennzeichnung.
- Die Zeilenreihenfolge folgt weiterhin `PartitionEntry.order`.

## Log Contract (neu)

- Logger `cmd_partitionscout.partition_table`, Level WARNING.
- Wenn eine Partition hinter dem Dateiende endet, enthält die Meldung die Partitionsnummer und den Text „Dateiende“.
- Die Meldung bei überlappenden Partitionen nennt die Partitionsnummern.
