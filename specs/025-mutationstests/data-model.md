# Data Model: Mutationstests

Alle Objekte leben in `tests/mutations.py` (Testhilfe, Python ≥ 3.10, nur Standardbibliothek). Keine persistierten Daten.

## Structures

Lage der ausgewerteten Strukturen eines unbeschädigten Abbilds, ermittelt aus der Auswertung des Originals (nicht aus festen Zahlen).

| Feld | Typ | Herkunft |
|---|---|---|
| `x_blocks` | int | `find_cmd_hd_signature().x_blocks` |
| `signature` | (start, end) Byte | `signature_offset_bytes`, Länge 16 |
| `config_block` | (start, end) | `X·512 + $400 … + $600` |
| `drive_slot(n)` | (start, end) | Platz n der Laufwerkstabelle im Konfigurationsblock (Lage wie in `dev_block.py`) |
| `table_sector(n)` | (start, end) | `PartitionTableResult.sectors[n].byte_offset`, 256 Byte |
| `entry(number)` | (start, end) | Partitionseintrag `number` (Sektor `number // 8`, Platz `number % 8`, 32 Byte) |
| `entry_field(number, field)` | (start, end) | `type` (+2), `name` (+5…+21), `start` (+21…+24), `size` (+30…+32), Lage wie in `partition_table.py` |
| `partition(number)` | (start, end) Block | Start und Größe des Eintrags |
| `files` | Liste | DHD-Datei und LUN-Dateien mit Größe (`find_lun_files`) |

Regel: Ein Katalogeintrag nennt eine Struktur und einen Versatz darin; `Structures` rechnet in eine Byteposition um. Liegt die Stelle nicht im Abbild (z. B. Folgesektor bei `klein`), ist der Katalogeintrag falsch → Fehler beim Aufbau, nicht beim Test.

## Mutation

| Feld | Typ | Bedeutung |
|---|---|---|
| `name` | str | eindeutig, sprechend, Test-ID (z. B. `folgesektoren-kette-zyklus`) |
| `scenario` | str | Szenario aus `test_data/real/` |
| `dhd_only` | bool | nur die DHD-Datei kopieren (für `viele_luns`) |
| `kind` | Enum | `truncate`, `set_bytes`, `structure`, `lun_file` (Arten aus FR-003) |
| `apply` | Callable[[Path, Structures], None] | verändert die Kopie im Ordner |
| `expected` | Expected | erwartetes Ergebnis |
| `gui_sample` | bool | gehört zur Stichprobe im Hauptfenster (FR-009a: 5–8 Einträge, mindestens einer je Art) |

Operationen für `apply` (Bausteine): `truncate(file, at)`, `set_bytes(file, at, data)`, `remove(file)`, `resize(file, size)`, `add_file(name, size)`.

Validierung (Test des Katalogs, SC-001): Namen eindeutig; mindestens 40 Einträge; mindestens 4 Szenarien, darunter einer mit LUN-Dateien; jede Art aus FR-003 vertreten; 5–8 Einträge mit `gui_sample`, darunter mindestens einer je Art.

## Expected

| Feld | Typ | Bedeutung |
|---|---|---|
| `step` | str | Titel des betroffenen Log-Schritts (z. B. „Partitionstabelle lesen“) |
| `severity` | `INFO` / `HINT` / `ERROR` | erwartete Stufe: `LogStep.severity` des Schritts bzw. des Eintrags mit Stichwort (research R3) |
| `keyword` | str | muss in `LogStep.result` oder einem Eintrag des Schritts vorkommen |
| `outcome` | dict | Ergebnis des Schritts, z. B. `{"table_status": "invalid_chain"}`, `{"x_blocks": None}`, `{"disks": 3, "partitions": 5}` |
| `open_item` | str \| None | Stichwort des offenen Punkts in `docs/OFFENE_PUNKTE.md`, wenn der heutige Stand bewusst festgehalten wird (FR-010) |

Prüfregel je Eintrag: Auswertung ohne Ausnahme in ≤ 0,5 s → `outcome` stimmt → Schritt hat Stufe `severity` und enthält `keyword` → Abdeckungsregel (`log_coverage.assert_view_hints_in_log`) erfüllt. Ist `open_item` gesetzt, prüft der Katalogtest zusätzlich, dass das Stichwort in `docs/OFFENE_PUNKTE.md` vorkommt.

## SweepVariant (Durchlauf)

| Feld | Typ |
|---|---|
| `offset` | int (Byteposition in der Kopie) |
| `value` | int (Ersatzwert) |

Erzeugt für alle Bytes in `config_block` und `table_sector(0..1)`; Werte nach research R1 (drei feste, vom Original verschiedene). Kein `Expected`, nur Absturzfreiheit und Zeit.
