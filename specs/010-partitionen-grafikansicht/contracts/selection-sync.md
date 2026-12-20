# Contract: Auswahlsynchronisation Grafik ↔ Tabelle

## `DiskView`

- `selected_key` (Property), `select_key(key | None)` – setzt die Auswahl in allen Balken; unbekannter Schlüssel ⇒ `None`.
- `clear_selection()`
- Signal `selection_changed(object)` – nur bei tatsächlicher Änderung, ausgelöst durch Klick in einem Balken oder `select_key`.
- `set_disks`, `clear`, `remove_disk` setzen die Auswahl auf `None` (Signal wird ausgelöst, wenn vorher eine Auswahl bestand).

## `PartitionTableView`

- `SelectionMode.SingleSelection`, `SelectionBehavior.SelectRows`; weiterhin `NoEditTriggers`, Sortierung aus, `NoContextMenu`, Header nicht klickbar.
- `select_partition_id(partition_id | None)` – wählt die Zeile mit dieser ID (UserRole) aus oder hebt die Auswahl auf.
- `selected_partition_id() -> int | None`
- Signal `partition_selected(object)` – ID oder `None` bei Änderung durch den Benutzer.

## `MainWindow`

- `disk_view.selection_changed(key)` ⇒ `table.select_partition_id(id)` bei `("partition", id)`, sonst `None`.
- `table.partition_selected(id)` ⇒ `disk_view.select_key(("partition", id))` bzw. `None`.
- `_syncing`-Flag verhindert Rückkopplung.
- Esc-Shortcut ⇒ `disk_view.clear_selection()` und `table.select_partition_id(None)`.
- `partition_legend` sichtbar genau dann, wenn eine Datei mit `partition_table_result.status == "success"` angezeigt wird.
