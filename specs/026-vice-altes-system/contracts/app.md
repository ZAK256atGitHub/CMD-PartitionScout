# Contract: Weitere Signaturen in der Anwendung

## `find_cmd_hd_signature(path) -> CmdHdSearchResult`

- Prüft jede Stelle X = 0, 128, 256, …, an der `X·512 + $5F0 + 16` noch in die Datei passt.
- Die erste Stelle mit Signatur ist das gewählte System (Felder wie bisher). Alle späteren Stellen mit Signatur stehen aufsteigend in `further_x_blocks`.
- Ohne Signatur oder bei Lesefehler ist `further_x_blocks = ()`, alle anderen Felder sind wie bisher `None`.

## `signature_candidates(file_size) -> tuple[int, ...]`

Alle Stellen X in Suchreihenfolge. Der frühere zweite Parameter `found_x` entfällt, alle Aufrufer werden angepasst.

## `build_disk_layouts(lun_files, drive_map, partitions=(), further_signatures=())`

`further_signatures` sind die Stellen X weiterer Signaturen. Je Stelle kommt ein `DiskNote` (`kind="further_signature"`, `short="weitere Signatur"`, `warning=True`) an den Datenträger ID 0/LUN 0, hinter die bisherigen Notizen. Ohne Angabe ändert sich nichts.

Aufrufer, die die Ansicht nachbilden, MÜSSEN den Parameter übergeben:

- `MainWindow._show_disk_set`, nur beim zweiten Aufruf mit Partitionen; der erste Aufruf dient nur zur Berechnung von `available_end_blocks`
- `tools/vice_testdata/evaluate.py`
- `analyse()` in `tests/test_analysis_log.py`

## Texte

| Ort | Stufe | Text |
|-----|-------|------|
| Grafik, Kurztext | ⚠ | `weitere Signatur` |
| Grafik, Tooltip / Log „Datenträger anordnen“ | Hinweis | `Datenträger 0: Weitere CMD-HD-Signatur bei X = 4096 (Datei $2005F0); HD-DOS benutzt sie nicht, es nimmt die erste ab X = 0.` |
| Log „CMD-HD-Signatur suchen“ | Hinweis | `Stelle X = 4096: weitere Signatur. HD-DOS benutzt sie nicht, es nimmt die erste ab X = 0.` |
| Log „CMD-HD-Signatur suchen“ | Info | `Stellen X = 512 bis X = 65408 (508 Stellen) hinter dem Treffer geprüft – keine weitere Signatur.` |
| Ergebnis des Schritts | – | bisheriger Text + `; dahinter 1 weitere Signatur, die HD-DOS nicht benutzt.` |

Die Zahlen sind Beispiele. Die Stellen hinter dem Treffer werden immer in einem Eintrag zusammengefasst, damit das Log kurz bleibt. Liegt nur eine Stelle dahinter, heißt es „Stelle X = … hinter dem Treffer geprüft – keine weitere Signatur.“
