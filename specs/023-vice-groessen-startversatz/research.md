# Research: Plattengrößen, Startversatz und Reste in Folgesektoren

Grundlage: Spec 021 (`specs/021-vice-testdaten-generator/research.md`) und Spec 022 (`specs/022-vice-geloeschte-partitionen/research.md`).

## R1 Startblock in `create sys`

- **Quelle**: BASIC-Listing von `create sys` v1.12 von der HD-System-Disk (`c1541 -read "create sys"`, `petcat -2`), Zeilen 1260 und 1350–1378.
- **Befund**:
  - Der Startblock wird als `so * 128` geführt, Vorgabe `so = 3` (384). Der Bildschirm zeigt `SYSTEM STARTING BLOCK = <n>` und darunter „USE + OR - TO CHANGE, RETURN TO ACCEPT.“ sowie „(NOTE: DEFAULT IS NORMALLY 384)“.
  - `+` erhöht `so`. Bei `so = 256` oder `so * 128 > tb - 2048` springt es auf 0 (`tb` = Gesamtgröße der Platte in 512-Byte-Blöcken aus SCSI „Read Capacity“).
  - `-` verringert `so` bis 0 und bleibt dort stehen.
  - Nach jeder Taste wird der Bildschirm neu aufgebaut (`{clr}`).
  - Ist `so = 0`, entfällt die Frage „CLEAR AREA BELOW SYSTEM?“ (Zeile 1421), es geht direkt mit „CREATING DEVICE TABLE“ weiter.
  - Die Systempartition 0 bekommt den Start `so * 128` und die Größe `$90` = 144 Blöcke (Zeilen 1660–1680), passend zum [VICE-Handbuch, Abschnitt 17.12 „The DHD disk image format“](https://vice-emu.sourceforge.io/vice_17.html#SEC440).
- **Decision**: Zulässig sind Startblöcke `start_block = k * 128` mit `0 ≤ k ≤ 255` (also 0 bis 32640) und `start_block ≤ tb − 2048`. `tb` ist die Plattengröße für VICE in Blöcken: `disk_size`, falls gesetzt, sonst `image_size`. Der Loader prüft das vor dem Start von VICE (FR-006).
- **Eingabe**: Das Werkzeug drückt `|k − 3|`-mal `+` bzw. `-`. Nach jeder Taste wartet es, bis der Bildschirm den neuen Wert zeigt, statt alle Tasten auf einmal in den Tastaturpuffer zu legen. Erst bei der richtigen Zahl folgt RETURN. Danach wartet es bei `k ≠ 0` auf „CLEAR AREA BELOW SYSTEM?“ und antwortet `Y`, bei `k = 0` wartet es direkt auf „PRESS RESET ON HD“.
- **Alternatives**: Über `+` mit Umlauf rückwärts zählen wurde verworfen, weil der Umlaufpunkt von `tb` abhängt. Alle Tasten auf einmal tippen wurde verworfen, weil der Tastaturpuffer des C64 nur 10 Zeichen fasst und die Neuausgabe Zeit braucht.
- **Folge für die Signatursuche**: Die Signatur liegt bei `start_block * 512 + $5F0`, X = `start_block`. Die Anwendung sucht X in Schritten von 128 ab 0 (`dhd_analysis.signature_candidates`). Alle zulässigen Startblöcke liegen damit auf Kandidaten. Werte, die kein Vielfaches von 128 sind, kann `create sys` gar nicht erzeugen. Der Grenzfall aus der Spec entfällt.

## R2 Plattengröße

- **Quelle**: [VICE-Handbuch, Abschnitt 1.4 „The disk drive emulation“](https://vice-emu.sourceforge.io/vice_1.html#SEC42), README des Werkzeugs, `create sys` Zeile 1350.
- **Befund**: VICE meldet der HD die Größe aus `-drive8fixedsize`. Mit 0 nimmt es die Dateigröße, die ein Vielfaches von 512 sein muss. Ohne Angabe wären es 8 GB. `create sys` liest die Größe über SCSI „Read Capacity“ und legt nur Systemkopf und Partitionstabelle an, schreibt also nicht über die ganze Platte. Die Untergrenze ergibt sich aus R1: `tb ≥ start_block + 2048`, bei Vorgabe 384 also 2432 Blöcke (ca. 1,2 MiB).
- **Decision**: Zwei neue Szenarien:
  - `klein`: 2 MiB (4096 Blöcke), Startblock 384. Nach dem System bleiben ca. 3500 Blöcke für Partitionen.
  - `gross`: 256 MiB (524288 Blöcke), Startblock 384 (Klärung in der Spec: mindestens 256 MiB).
  `disk_size` bleibt unbenutzt, Datei- und Plattengröße sind gleich. Den Fall „Datei kleiner als Platte“ deckt `hinter_dateiende` ab.
- **Rationale**: 2 MiB liegt nah an der Untergrenze, lässt aber Platz für mehrere Typen. Damit sind echte Plattengrößen von 1 MiB (Datei von `hinter_dateiende`), 2, 8 (Platte von `hinter_dateiende`), 32 und 256 MiB abgedeckt (SC-003).
- **Alternatives**: Eine Platte genau an der Untergrenze (2432 Blöcke) wurde verworfen, weil darauf nur eine kleine Partition passt und das kaum mehr prüft als `klein`.

## R3 Partitionen hinter 32 MiB auf der großen Platte

- **Befund**: HD-Tools hängt neue Partitionen hinten an (Spec 022 R8). Native-Partitionen wachsen in 256er-Schritten. Ihre Obergrenze in HD-Tools ist noch nicht ausprobiert (vermutlich 65280 Blöcke à 256 Byte, knapp 16 MiB).
- **Decision**: `gross` legt vier Native-Partitionen mit je 32768 Blöcken (8 MiB) an, danach eine 1541-, eine 1581- und eine kleine Native-Partition. Deren Start liegt bei über 32 MiB (FR-003). 8 MiB bleibt sicher unter der vermuteten Obergrenze. Das Werkzeug drückt dafür 127-mal `+` im Größenfeld. `_steps` in `hdtools.py` tippt das schon heute.
- **Zu bestätigen beim ersten Lauf**: Dauer des Größenfelds mit 127 Tastendrücken. Ist es zu langsam, nutzt `gross` stattdessen mehr kleinere Native-Partitionen. Die Anforderung „Start über 32 MiB“ bleibt dabei bestehen.

## R4 Scrubben und Sollwerte mit anderem X

- **Befund**: `scrub.keep_list` und `evaluate.Evaluation.config_block_range` rechnen schon mit `evaluation.x_blocks`. `manifest.py` speichert nur Bereiche und Prüfsummen. Die einzigen festen Werte 384 stehen in Tests für `leer` und `hinter_dateiende` (`tests/test_dev_block.py`, `tests/test_disk_set.py`). Dort stimmen sie, weil diese Szenarien die Vorgabe nutzen.
- **Decision**: Scrub, Manifest und Evaluate bleiben unverändert. Neue Tests nehmen X aus den Sollwerten (`scenario_values.start_block`, ersatzweise 384).
- **Sollwerte**: `build_expected` schreibt `scenario_values.start_block` nur, wenn die Szenariodatei einen Startblock nennt. So bleiben die bisherigen `expected.json` byte-gleich (gleiches Muster wie Spec 022 R5 für `steps`/`deleted`). Die Plattengröße steht schon heute im Manifest (`size_bytes`) und braucht keinen neuen Schlüssel.

## R5 Szenarien für den Startversatz

- **Decision**:
  - `start_null`: 32 MiB, Startblock 0 (3-mal `-`), fünf Partitionen verschiedener Typen. Prüft den ersten Kandidaten der Signatursuche und den Ablauf ohne „clear area“.
  - `start_hoch`: 32 MiB, Startblock 4096 (`k = 32`, 29-mal `+`), dieselben Partitionen. Unterhalb von X liegen 2 MiB Nullen. Die Signatursuche muss 32 Kandidaten überspringen.
- **Rationale**: Gleiche Partitionen in beiden Szenarien machen Unterschiede in den Sollwerten allein am Startblock sichtbar. Damit gibt es echte Abbilder mit X = 0, 384 und 4096 (SC-003).
- **Alternatives**: Startblock an der Obergrenze 32640 wurde zurückgestellt (wäre 252-mal `+`). Er prüft nichts, was 4096 nicht schon prüft. Startversatz mit `klein` oder `gross` zu verbinden wurde verworfen, damit ein Fehler eindeutig einer Eigenschaft zugeordnet werden kann.

## R6 Reste in Folgesektoren

- **Befund**: Ein Sektor der Partitionstabelle hat 256 Byte, also 8 Einträge à 32 Byte. Sektor 0 = Nummern 0–7, Sektor 1 = 8–15, Sektor 2 = 16–23. Das Analyse-Log meldet je Sektor „<n> leere Einträge in Sektor <i> übersprungen.“. Der vorhandene Test `test_log_counts_deleted_entries_as_empty_entries` prüft das für alle Szenarien mit `deleted` und jeden gelesenen Sektor. HD-Tools überspringt beim Blättern belegte Nummern (Spec 021), hohe Nummern kosten nur mehr Tastendrücke.
- **Decision**: Neues Szenario `folgesektoren` (32 MiB, Startblock 384) mit Schritten:
  1. anlegen 1 (1541), 9 (1541), 10 (native 256), 17 (1541), 18 (native 256), 20 (1581)
  2. löschen 10, 17, 18, 20
  3. anlegen 11 (1541)
  Ergebnis: Sektor 1 enthält belegte Einträge 9 und 11 sowie den Rest 10. Sektor 2 enthält nur die Reste 17, 18 und 20 und keine belegten Einträge (Grenzfall aus der Spec). Löschen in der Mitte (10) lässt die Folgenden nachrücken.
- **Tests**: Die bestehenden Prüfungen für Szenarien mit `deleted` greifen automatisch. Neu kommt nur ein Test dazu, dass ein eingechecktes Abbild Reste in mindestens zwei Folgesektoren hat, davon einer ohne belegte Einträge (FR-011, SC-006).

## R7 Laufzeit der Tests mit dem 256-MiB-Abbild

- **Befund**: `tests/real_images.unpack` dekomprimiert in den Speicher, berechnet die SHA-256 und schreibt die Datei nach `tmp_path`. Das passiert je Test. Für `gross` laufen voraussichtlich 4 parametrisierte Tests plus der neue Größentest.
- **Schätzung**: xz-Dekomprimierung von weitgehend genullten Daten, SHA-256 und Schreiben von 256 MiB dauern zusammen ca. 1 s. Das sind etwa 5 s für alle Tests, deutlich unter SC-004 (höchstens 30 s mehr).
- **Decision**: Fixture zunächst unverändert lassen und die Laufzeit vor und nach dem Feature messen. Liegt der Zuwachs über 30 s, entpackt `real_image` jedes Szenario nur einmal je Testlauf (`tmp_path_factory`, nur lesend genutzt).
- **Größe der eingecheckten Datei**: 256 MiB fast nur Nullen ergeben mit xz deutlich unter 1 MiB (geschätzt unter 100 KB; 32 MiB `leer` ergibt wenige KB). SC-005 wird beim ersten Lauf bestätigt.

## R8 Analyse-Log

- **Befund**: Keines der Module der Auswertung ändert sich (`project_file`, `dhd_analysis`, `dev_block`, `disk_set`, `partition_table`, `MainWindow._show_disk_set`). Signatursuche, Laufwerkstabelle und Aufteilung rechnen schon allgemein mit X und der Plattengröße.
- **Decision**: `analysis_log.py`, `GLOSSARY`, `tools/vice_testdata/evaluate.py` und `analyse()` in `tests/test_analysis_log.py` bleiben unverändert. Die neuen Abbilder laufen durch die vorhandenen Tests „Log ohne Fehler, Hinweise wie erwartet“. Zusätzlich prüft ein neuer Test, dass der Log-Eintrag zur Signatur das X aus den Sollwerten nennt. Fällt dabei ein Fehler der Auswertung auf, wird er als eigener Bugfix behandelt und nach CLAUDE.md mit dem Log mitgezogen.

## R9 Laufzeit von `build`

- **Schätzung**: je neues Szenario ca. 11 s Installation plus 3–5 s je Partition plus `$=P`: `klein` ca. 30 s, `start_null`/`start_hoch` je ca. 40 s, `folgesektoren` ca. 60 s, `gross` ca. 60–90 s, je nach Größenfeld. `build --all` wächst damit um ca. 4–5 min. Ein Zeitziel für `--all` gibt die Spec bewusst nicht vor. Die Laufzeit von `volle_tabelle` bleibt ein eigener Punkt.

### Nachtrag R7: Ausgangswert (T001, 2026-12-16)

`.venv/bin/python -m pytest -q --durations=10` vor dem Feature: 455 Tests bestanden in 5,90 s. Langsamster Test 0,30 s (`test_analysis_log.py::test_real_leer`), die übrigen der zehn langsamsten 0,16–0,21 s.

### Nachtrag R3, R7, R9: Ergebnisse der ersten Läufe (T013, T018, T019, T023, 2026-12-16)

| Szenario | 1. Lauf | 2. Lauf | xz-Datei |
|---|---|---|---|
| `start_null` | `OK`, 28,6 s | `UNVERÄNDERT`, 27,7 s | 5,5 KB |
| `start_hoch` | `OK`, 34,8 s | `UNVERÄNDERT`, 31,6 s | 5,5 KB |
| `klein` | `OK`, 23,6 s | `UNVERÄNDERT`, 24,0 s | 0,9 KB |
| `gross` | `OK`, 87,4 s | `UNVERÄNDERT`, 144,0 s | 39 KB |
| `folgesektoren` | `OK`, 44,6 s | `UNVERÄNDERT`, 247,9 s | 5,4 KB |

- **R1 bestätigt**: Bei Startblock 0 fragt `create sys` nicht nach dem Bereich darunter. 29-mal `+` für 4096 kostet ca. 4–7 s mehr Installationszeit. Die Anwendung findet die Signatur bei X = 0 und X = 4096.
- **R3 bestätigt**: HD-Tools nimmt Native-Partitionen mit 32768 Blöcken an. Das Größenfeld mit 127-mal `+` dauert ca. 1 s je Partition. Die Partitionen nach den vier 8-MiB-Partitionen beginnen hinter 32 MiB.
- **R7 bestätigt**: Testsuite nach dem Feature 523 Tests in 12,86 s (vorher 455 in 5,90 s), also ca. 7 s mehr, deutlich unter 30 s. Die langsamsten Tests sind die sechs mit `gross` (0,7–1,5 s). `real_image` bleibt unverändert.
- **Ausreißer**: Einzelne Schritte dauerten ohne erkennbares Muster viel länger als sonst: Installation von `gross` im 1. Lauf 59,8 s (sonst ca. 11 s), Schreiben der Partition `ENDE` im 2. Lauf von `gross` 107,7 s (sonst 0,2 s), Installation von `folgesektoren` im 2. Lauf 212,4 s (sonst 9,3 s). Die Ergebnisse waren trotzdem byte-gleich, kein Neustart wurde ausgelöst. Vermutlich wurde der Rechner zeitweise ausgebremst (andere Last, VM); als offener Punkt in `docs/OFFENE_PUNKTE.md` festgehalten.
- **R7 Nachbesserung (Platz in `tmp_path`)**: Beim Gesamtlauf T024 schlugen 42 Tests mit „Disk quota exceeded“ fehl. `/tmp` ist hier ein tmpfs mit Quota, `tmp_path` lag darin. Jeder Test mit `gross` schrieb 256 MiB, pytest behält die Ordner der letzten drei Läufe, zusammen 7,6 GB. Abhilfe: `tests/real_images.unpack` schreibt die Datei sparse und überspringt 64-KB-Blöcke aus lauter Nullen. Der Inhalt beim Lesen und die SHA-256 bleiben gleich. Neuer Test `test_unpack_writes_large_images_sparse`. Danach belegt ein ganzer Testlauf ca. 190 MB, fast nur durch `volle_tabelle` (ca. 16 MB je Kopie). Gesamtdauer 524 Tests in 12,4 s.
