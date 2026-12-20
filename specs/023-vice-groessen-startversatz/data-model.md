# Data Model: Plattengrößen, Startversatz und Reste in Folgesektoren

Erweitert das Datenmodell von Spec 021 und Spec 022. Nur Änderungen sind aufgeführt.

## Scenario (`tools/vice_testdata/scenario.py`)

| Feld | Typ | Neu/geändert | Bedeutung |
|------|-----|--------------|-----------|
| `start_block` | `int \| None` | neu | Startblock für `create sys` aus der Szenariodatei; `None` = Vorgabe 384 |
| `install_start_block` | Property `int` | neu | `start_block`, falls gesetzt, sonst 384 |
| `disk_blocks` | Property `int` | neu | Plattengröße für VICE in 512-Byte-Blöcken: `(disk_size_bytes or image_size_bytes) // 512` |

Alle übrigen Felder (`image_size_bytes`, `disk_size_bytes`, `steps`, `deleted`, …) bleiben unverändert.

### Prüfung beim Laden (zusätzlich zu Spec 021/022)

Schlüssel in der TOML-Datei: `start_block` (optional, ganze Zahl).

| Regel | Meldung (Feld `start_block`) |
|-------|------------------------------|
| keine ganze Zahl oder bool | „ganze Zahl erwartet“ |
| `start_block % 128 != 0` | „<n> ist kein Vielfaches von 128“ |
| `start_block < 0` oder `> 32640` | „<n> liegt nicht in 0–32640“ |
| `start_block > disk_blocks − 2048` | „<n> lässt hinter dem System keine 2048 Blöcke frei (Platte: <disk_blocks> Blöcke)“ |
| Vorgabe 384 verletzt die letzte Regel (Platte < 2432 Blöcke) | dieselbe Meldung mit Feld `image_size` bzw. `disk_size` |

Die Prüfung läuft wie bisher in `scenario_from_dict`, ohne `tomllib`, und vor dem Start von VICE (Exit-Code 2).

## Installation (`tools/vice_testdata/hdtools.py`)

`install_dos(session, start_block=384)`:

1. `CREATE SYS` laden, `RUN`, warten auf „PRESS <RETURN>“, RETURN.
2. Warten auf „RETURN TO ACCEPT“.
3. Solange der Bildschirm nicht `SYSTEM STARTING BLOCK = <start_block>` zeigt: je nach Richtung `+` oder `-` tippen und auf den nächsten Wert warten (R1).
4. RETURN.
5. Bei `start_block != 0`: warten auf „CLEAR AREA BELOW SYSTEM?“, `Y`.
6. Warten auf „PRESS RESET ON HD“ (`INSTALL_TIMEOUT`).

Bei `start_block = 384` entspricht der Ablauf genau dem bisherigen: kein Tastendruck in Schritt 3.

## Sollwerte (`tools/vice_testdata/expected.py`)

| Schlüssel | Bedingung | Inhalt |
|-----------|-----------|--------|
| `scenario_values.start_block` | nur wenn die Szenariodatei `start_block` nennt | Startblock (= erwartetes X) |

Bisherige Szenarien bekommen den Schlüssel nicht, ihre `expected.json` bleiben byte-gleich (R4).

## Neue Szenarien (`tools/vice_testdata/scenarios/`)

| Name | Größe | Startblock | Inhalt | prüft |
|------|-------|------------|--------|-------|
| `klein` | 2 MiB | (384) | 1541, 1581, Native 256 | US1, kleine Platte |
| `gross` | 256 MiB | (384) | 4 × Native 32768, 1541, 1581, Native 256 | US1, große Platte, Start > 32 MiB |
| `start_null` | 32 MiB | 0 | 1541, 1571, 1581, Native 512, 81-C | US2, X = 0 |
| `start_hoch` | 32 MiB | 4096 | wie `start_null` | US2, X > 384 |
| `folgesektoren` | 32 MiB | (384) | Schritte nach R6 | US3, Reste in Sektor 1 und 2 |

Die genauen Namen der Partitionen legt die jeweilige Szenariodatei fest (Muster aus Spec 021: Großbuchstaben, höchstens 16 Zeichen).
