# Data Model: Mehrere SCSI-Laufwerke im Testdaten-Generator

Erweitert das Datenmodell von Spec 021–023. Nur Änderungen sind aufgeführt.

## ScenarioDrive (`tools/vice_testdata/scenario.py`, neu)

| Feld | Typ | Bedeutung |
|------|-----|-----------|
| `scsi_id` | `int` | SCSI-ID 0–6 |
| `lun` | `int` | LUN 0–7 |
| `size_bytes` | `int` | Dateigröße, positives Vielfaches von 512 |
| `in_table` | `bool` | `True`: wird mit „add drive“ eingetragen; `False`: Datei liegt nur im Ordner |

Eigenschaft `file_suffix`: `s<ID><LUN>`, z. B. `s10`.

## Scenario (Änderung)

| Feld | Typ | Bedeutung |
|------|-----|-----------|
| `drives` | `tuple[ScenarioDrive, ...]` | weitere Laufwerke in der Reihenfolge der Szenariodatei; die mit `in_table = True` in genau dieser Reihenfolge der Laufwerkstabelle |
| `drives_before_steps` | `int \| None` | Zahl der Laufwerke mit `in_table`, die vor den Partitionsschritten eingetragen werden; die übrigen danach. `None` (Vorgabe) = alle vorher. Grund: HD-Tools 1.12 legt bei voller Laufwerkstabelle keine Partition an (research.md, Nachtrag R4). |
| `delete_fails` | `bool` | `True`: Die Löschschritte am Ende ändern die Partitionstabelle nicht (Löschfehler über Laufwerksgrenzen, research.md Nachtrag R8). Nur mit `[[step]]`, mindestens ein Löschschritt, Löschschritte nur am Ende. `partitions` = Endzustand ohne die Löschschritte, `deleted` leer. |

Ohne `[[drive]]` ist `drives` leer, und alles bleibt wie bisher.

### Prüfung beim Laden

| Regel | Feld | Meldung |
|-------|------|---------|
| `id` keine ganze Zahl in 0–6 | `drive[i].id` | „<n> liegt nicht in 0–6“ |
| `lun` keine ganze Zahl in 0–7 | `drive[i].lun` | „<n> liegt nicht in 0–7“ |
| ID 0/LUN 0 | `drive[i]` | „ID 0/LUN 0 ist die DHD-Datei selbst“ |
| ID/LUN doppelt | `drive[i]` | „ID <d>/LUN <l> ist doppelt“ |
| `size` fehlt oder kein positives Vielfaches von 512 | `drive[i].size` | wie `parse_size` |
| mehr als 55 Laufwerke mit `in_table` (einschließlich ID 0/LUN 0) | `drive` | „höchstens 54 weitere Laufwerke in der Laufwerkstabelle“ |
| unbekannter Schlüssel | `drive[i]` | „unbekannte Schlüssel …“ |
| `in_table` nicht bool | `drive[i].in_table` | „true oder false erwartet“ |
| `drives_before_steps` ohne `[[drive]]` | `drives_before_steps` | „braucht [[drive]]“ |
| `drives_before_steps` keine ganze Zahl in 0 bis Zahl der Laufwerke mit `in_table` | `drives_before_steps` | „<n> liegt nicht in 0–<m>“ |
| `delete_fails` nicht bool | `delete_fails` | „true oder false erwartet“ |
| `delete_fails` ohne `[[step]]` | `delete_fails` | „braucht [[step]]“ |
| `delete_fails` ohne Löschschritt | `delete_fails` | „braucht mindestens einen Löschschritt“ |
| Anlegen nach einem Löschschritt bei `delete_fails` | `delete_fails` | „Löschschritte nur am Ende“ |

## Laufwerke eintragen (`tools/vice_testdata/hdtools.py`, neu)

`add_drive(session, drive) -> tuple[tuple[int, int], ...]`:

1. `ADD DRIVE` von der System-Disk laden, `RUN`.
2. Hinweis auf den Konfigurationsmodus („PRESS RETURN TO CONTINUE...“) mit RETURN bestätigen. Der Modus ist vorher per Klick gesetzt, wie in `enter_config_mode`, aber ohne HD-Tools zu starten; `enter_config_mode` wird dafür in den Klick und den Start von HD-Tools getrennt (Vorversuch T001).
3. „ADD OR REMOVE DRIVE (A/R)?“ → `A` + RETURN.
4. Warten auf „ADD DRIVE TO SYSTEM (Y/N)?“; prüfen, dass die gefundene ID/LUN der erwarteten entspricht (sie steht in derselben Zeile wie „DRIVE FOUND:  3.15 MB“ ab Spalte 31, z. B. `1   0`), sonst `N` und Fehler.
5. „ADD DRIVE TO SYSTEM (Y/N)?“ → `Y` + RETURN.
6. Warten auf `READY.` nach „WRITING HARDWARE BLOCK“; die neu gezeichnete Tabelle „CURRENTLY RECOGNIZED SCSI DRIVES“ lesen und als Liste `(id, lun)` in Tabellenreihenfolge zurückgeben (vier Spalten à 14 Plätze, spaltenweise; Spalte *c* in den Zeichen `c·10` bis `c·10+9` mit ID und LUN, ` -   -` = frei).

„NO NEW DRIVES FOUND“, „NO ROOM IN DRIVE TABLE“, „SCSI ERROR“ und „ERROR: INCORRECT BLOCK SIZE“ führen zu `HdToolsError` mit Bildschirmtext.

## Ablauf (`tools/vice_testdata/build.py`)

1. Rohdatei DHD anlegen; alle LUN-Dateien in voller Größe (sparse) in einem Nebenordner `<workdir>/luns/` anlegen.
2. HD-DOS installieren (wie bisher).
3. Für die ersten `drives_before_steps` Laufwerke mit `in_table` (Vorgabe: alle) in Szenarioreihenfolge: LUN-Datei aus dem Nebenordner neben die DHD-Datei legen, frisches VICE im Konfigurationsmodus, `add_drive`.
4. Partitionsschritte wie bisher (Anlegen/Löschen).
5. Die übrigen Laufwerke wie in 3, danach LUN-Dateien mit `in_table = False` neben die DHD-Datei legen.
6. Laufwerksstatus, `$=P`, Scrubben aller Dateien, Vergleich der Auswertung, Ablage.

## Sollwerte (`tools/vice_testdata/expected.py`)

| Schlüssel | Bedingung | Inhalt |
|-----------|-----------|--------|
| `c64.drives` | nur bei Szenarien mit `drives` | Liste `[id, lun]` in Tabellenreihenfolge, gelesen von „add drive“ nach dem letzten Durchgang |
| `scenario_values.drives` | nur bei Szenarien mit `drives` | Liste `{id, lun, size_bytes, in_table}` in Szenarioreihenfolge |
| `scenario_values.drives_before_steps` | nur bei gesetztem Schlüssel | Zahl |
| `scenario_values.delete_fails` | nur bei `delete_fails = true` | `true` |
| `deviations` | wie bisher | zusätzlich Abweichungen zwischen `c64.drives` und der erwarteten Reihenfolge |

## Manifest (`tools/vice_testdata/manifest.py`)

`ManifestEntry.lun_files: tuple[LunFileEntry, ...]` (optional, leer = Schlüssel fehlt in der JSON-Datei):

| Feld | Bedeutung |
|------|-----------|
| `image` | z. B. `viele_luns.s10.xz` |
| `size_bytes` | Größe entpackt |
| `sha256_raw` | Prüfsumme vor dem Scrubben |
| `sha256_scrubbed` | Prüfsumme nach dem Scrubben (vollständig genullt) |

## Test-Hilfen (`tests/real_images.py`, `tests/conftest.py`)

- `unpack(name, target_dir) -> Path`: entpackt DHD-Datei und alle `lun_files` in `target_dir`, stromweise, mit SHA-256-Prüfung, sparse; gibt den Pfad der DHD-Datei zurück.
- `real_image(name)`: sitzungsweit je Szenario einmal entpackt (`tmp_path_factory`), nur lesend.
