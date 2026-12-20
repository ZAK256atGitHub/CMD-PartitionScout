# UI Contract: CMD-HD-Partitions-Tabelle

## Location

- The table is placed above the graphical disk view.
- The existing disk view, disk title, marker, and window size remain unchanged.

## Columns

1. `Partitions-ID`
2. `Name`
3. `Typ`
4. `Startposition`
5. `Größe`
6. `Systempartition`

## Read-Only Contract

- Cells cannot be edited.
- No sorting action is offered.
- No filtering or search is offered.
- No selection, double-click, context menu, or properties action is implemented.

## Row Contract

- One valid partition produces one row.
- Row order follows `PartitionEntry.order`.
- Invalid entries are not displayed.
- Identical names create separate rows identified by `partition_id`.

## System Contract

- System partition row shows `Ja - System` in the last column.
- Other rows show `Nein`.
- The label is visible without selecting a row.

## Update Contract

- Opening with valid partition data rebuilds rows.
- Closing clears all rows.
- Reopening replaces prior rows completely.
- Missing or invalid partition data produces an empty table.

## Änderung

- Spec 009 ändert den Inhalt der Spalte `Partitions-ID` (Partitionsnummer ab 0) und übernimmt Partitionen hinter dem Dateiende: siehe `specs/009-fix-partitionstabelle-referenz/contracts/partition-table-view.md`.
