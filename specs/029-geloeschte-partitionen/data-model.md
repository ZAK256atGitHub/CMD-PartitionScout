# Data Model: Reste gelöschter Partitionen (Spec 029)

## Eintragsarten (`entry_decision`, `partition_table.py`)

| Art | Konstante | Bedingung | Weiterverarbeitung |
|---|---|---|---|
| leer | `ENTRY_EMPTY` | Typ `00`, Name nur `$00`/`$A0`, Start und Größe null | nur gezählt |
| Rest | `ENTRY_DELETED` (neu) | Typ `00`, Name mit einem Byte außer `$00`/`$A0`, oder Start bzw. Größe ungleich null | `DeletedEntry` in `result.deleted` |
| verworfen | `ENTRY_REJECTED_SYSTEM` | wie bisher | Hinweis im Log |
| übernommen | `ENTRY_ACCEPTED` | wie bisher | `PartitionEntry` in `result.partitions` |

Die Reihenfolge der Prüfung ist: Typ `00` → leer oder Rest. Danach folgen Systempartition und übernommen wie bisher.

## `DeletedEntry` (neu, `partition_model.py`)

Eingefrorener Datentyp:

| Feld | Typ | Bedeutung |
|---|---|---|
| `partition_number` | `int` | Platz in der Tabelle (Sektor × 8 + Platz). Eindeutige Kennung des Rests |
| `partition_name` | `str` | dekodierter Name (`decode_petascii`), kann leer sein |
| `start_scsi_blocks` | `int` | früherer Startblock (Bytes 21–23) |
| `size_scsi_blocks` | `int` | Größe in Blöcken (Bytes 30–31), kann 0 sein |
| `byte_offset` | `int` | Dateiversatz des Eintrags (für Log-Werte) |
| `raw_data` | `bytes` | die 32 Bytes des Eintrags |

Ein `DeletedEntry` hat keine `partition_id`, keinen Typ und kein `order`. Er nimmt nicht teil an `overlapping_pairs`, `split_partitions` (außer vorübergehend in `deleted_ranges`), `partition_placements`, `volume_info` und den Zählungen.

## `PartitionTableResult` (geändert)

Neues Feld `deleted: tuple[DeletedEntry, ...] = ()`, nach Nummer aufsteigend. Bei `status != "success"` ist es leer. Die Log-Einträge für Reste bei fehlerhafter Tabelle entstehen wie bisher direkt aus `sectors` über `entry_decision`.

## `LogTarget` (geändert, `analysis_log.py`)

Neue Art `TARGET_DELETED = "deleted"`, `value` = `partition_number` des Rests.

## Glossar (geändert)

Neuer Begriff `gelöschte Partition` mit Muster `\bgelöschte(?:n|r)? Partition(?:en)?\b` (Text siehe research R6).

## Tabellenansicht (geändert, `partition_table_view.py`)

| Element | Neu/geändert |
|---|---|
| `set_partitions(partitions, volume_info=None, deleted=())` | hängt Rest-Zeilen an (research R4) |
| `DELETED_ROLE` | Item-Rolle mit der Nummer des Rests. `UserRole` ist bei Rest-Zeilen `None` |
| `deleted_entry_selected` | Signal, Nummer oder `None` |
| `row_for_deleted_number(n)`, `select_deleted_number(n)`, `selected_deleted_number()` | neue Methoden |

## Grafik (geändert)

| Element | Datei | Neu/geändert |
|---|---|---|
| `deleted_ranges(layouts, entry)` | `disk_set.py` | `dict[disk_index, (local_start, local_end)]` mit `local_end` exklusiv |
| `DELETED_OUTLINE_COLOR` | `partition_bar.py` | `"#1f4fbf"` |
| `PartitionBarWidget.set_deleted_range(range)` / `deleted_range` | `partition_bar.py` | lokaler Bereich oder `None` |
| `PartitionBarWidget.deleted_outline_rect()` | `partition_bar.py` | gezeichnetes Rechteck oder `None` (testbar) |
| `DiskView.show_deleted_ranges(ranges)` / `deleted_ranges` | `disk_view.py` | verteilt auf die Balken. `select_key`/`clear_selection`/`_rebuild` setzen zurück |

## Zustandsübergänge der Auswahl

```text
keine Auswahl ──Tabelle: Partition──▶ Partition ausgewählt (Grafik markiert)
keine Auswahl ──Tabelle: Rest───────▶ Rest ausgewählt (Grafik: Umrandung, keine Markierung)
Rest ausgewählt ──Grafik-Klick auf Abschnitt──▶ Partition ausgewählt (Umrandung weg)
Rest ausgewählt ──Tabelle: Partition──▶ Partition ausgewählt (Umrandung weg)
jede Auswahl ──Esc / Datei schließen / neu öffnen──▶ keine Auswahl (Umrandung weg)
Log-Eintrag mit TARGET_DELETED ──▶ Rest ausgewählt (Reiter Partitionstabelle)
```
