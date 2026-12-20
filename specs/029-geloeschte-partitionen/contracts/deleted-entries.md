# Contract: Reste gelöschter Partitionen (Spec 029)

Interne Schnittstellen zwischen Auswertung, Ansichten und Analyse-Log. Alles ohne Qt, außer wo vermerkt.

## `entry_decision(raw_entry, partition_number, location) -> EntryDecision`

- Typ-Byte `00`, Name (Bytes 5–20) nur aus `$00`/`$A0`, Start (21–23) und Größe (30–31) null → `EntryDecision(ENTRY_EMPTY)` (wie bisher).
- Typ-Byte `00` und Name mit einem Byte außer `$00`/`$A0` oder Start bzw. Größe ungleich null → `EntryDecision(ENTRY_DELETED)` (neu).
- Alle anderen Fälle unverändert.

## `read_partition_table(...) -> PartitionTableResult`

- `result.partitions`: unverändert gegenüber Spec 028 (gleiche Einträge, gleiche `partition_id`s, gleiche `order`).
- `result.deleted`: alle Einträge mit `ENTRY_DELETED` in Tabellenreihenfolge, als `DeletedEntry`. Leer, wenn `status != "success"`.

## `deleted_ranges(layouts, entry: DeletedEntry) -> dict[int, tuple[int, int]]`

- Gleiche Aufteilung auf Datenträger wie `split_partitions` für eine Partition mit `start_scsi_blocks`/`size_scsi_blocks` des Rests.
- Rückgabe: `disk_index -> (local_start, local_end)` mit `local_end` exklusiv. Datenträger ohne Überdeckung fehlen. Ein Bereich hinter allen Datenträgern gehört wie bei Partitionen zum letzten Datenträger.
- `size_scsi_blocks == 0` → `{}`.

## Analyse-Log (`build_open_log` → Schritt „Partitionstabelle lesen“)

| Fall | Stufe | Text (Kern) | Werte | Sprungziel |
|---|---|---|---|---|
| Rest, Tabelle gültig | Info | `Eintrag {n} „{name}“: Rest einer gelöschten Partition (Typ-Byte $00), früher Start bei Block {s}, {g} Blöcke – wird in der Partitionstabelle als gelöscht gezeigt.` | Dateiversatz, `Byte $00` | `LogTarget(TARGET_DELETED, n)` |
| Rest ohne Namen | Info | `Eintrag {n} ohne Namen: Rest einer gelöschten Partition …` | wie oben | wie oben |
| Rest, Tabelle fehlerhaft | Info | `… – erkannt, wird wegen des Fehlers nicht angezeigt.` | wie oben | keines |
| leere Einträge | Info | `{k} leere(r) Eintrag/Einträge in Sektor {i} übersprungen.` (ohne Reste) | – | keines |
| Partition mit 0 Blöcken | Hinweis | `Partition {n} „{name}“, …, 0 Blöcke – übernommen. Sie ist laut Partitionstabelle 0 Blöcke groß.` | wie bisher | `LogTarget(TARGET_PARTITION, id)` |
| Ergebnis mit Resten | – | `{p} Partitionen gefunden, dazu {r} Rest(e) gelöschter Partitionen.` | – | – |

| Ergebnisschritt „Reiter „Partitionen““ mit Resten (`_step_result`) | Info | `Reiter „Partitionen“: {p} Partitionen und {r} Rest(e) gelöschter Partitionen in der Tabelle.` (ohne Reste unverändert) | – | – |

Pluralformen: `1 Rest einer gelöschten Partition` / `{r} Reste gelöschter Partitionen`.

Der Ergebnisschritt nennt dieselbe Zahl von Zeilen, die die Tabelle zeigt: echte Partitionen plus Reste (Analyse G1).

Invariante je gelesenem Sektor: leere Einträge + Reste + übrige Einträge (übernommen, verworfen, wegen Fehler nicht angezeigt) = 8.

## Tabellenansicht (Qt)

- `set_partitions(partitions, volume_info=None, deleted=())`: Echte Partitionen zuerst, Reihenfolge wie bisher. Danach je Rest eine Zeile nach Nummer, Spalten nach research R4, kursiv und gedämpft, mit Tooltip.
- Auswahl einer Rest-Zeile: `partition_selected(None)`, dann `deleted_entry_selected(n)`.
- Auswahl einer Partition oder Aufheben: `deleted_entry_selected(None)` (nur wenn vorher ein Rest ausgewählt war).
- `select_deleted_number(n)` wählt ohne Signal aus, wie `select_partition_id`.

## Grafik (Qt)

- `DiskView.show_deleted_ranges(ranges | None)`: Jeder Balken bekommt seinen Bereich oder `None`. Dazu scrollt die Ansicht zur ersten betroffenen Zeile. Die Auswahl von Abschnitten bleibt unberührt.
- `DiskView.select_key(key)` mit `key is not None` und `clear_selection()` rufen zusätzlich `show_deleted_ranges(None)` auf.
- `PartitionBarWidget.deleted_outline_rect()`: Rechteck von x(Startblock) bis x(Endblock) über alle überdeckten Abschnitte samt Lücken. `None`, wenn kein Abschnitt überdeckt ist. Gezeichnet gestrichelt, 2 px, `DELETED_OUTLINE_COLOR`.
- Mausklick und Tooltip der Balken ändern sich nicht. Reste sind nicht anklickbar.

## MainWindow (Qt)

- `_show_disk_set`: übergibt `partition_table_result.deleted` an `set_partitions` (nur bei gültiger Tabelle) und merkt sich `layouts` und `deleted`.
- `_on_table_deleted_selected(n)`: `n is None` → `show_deleted_ranges(None)`. Sonst `disk_view.clear_selection()` und `show_deleted_ranges(deleted_ranges(layouts, rest))`.
- `_on_log_target(TARGET_DELETED, n)`: Reiter Partitionstabelle, `select_deleted_number(n)`, `_on_table_deleted_selected(n)`. Unbekannte Nummer → nichts tun.
