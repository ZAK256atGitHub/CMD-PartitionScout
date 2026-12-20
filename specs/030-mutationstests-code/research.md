# Research: Mutationstests am Code

Grundlage sind Probeläufe am 17.12.2026 in einer Kopie des Repositorys (Stand vom 17.12.2026 nach Spec 029, ruff, mypy und dem Umstellen der Kommentare auf Englisch) mit mutmut 3.10.0, Python 3.14, Linux, 12 Kerne, `/tmp` als tmpfs mit Benutzerquote. Das Repository selbst blieb dabei unverändert.

## R1 Werkzeug

**Decision**: mutmut 3.10.0, in `pyproject.toml` als `mutmut>=3.10,<3.11` unter `dev`.

**Rationale**:
- Laut Paketbeschreibung läuft mutmut unter Linux, macOS und Windows. Unter Windows startet es je Mutant einen neuen Prozess (`spawn`) und ist deshalb langsamer. Es verlangt Python ≥ 3.10, wie die Anwendung.
- Die Konfiguration steht in `[tool.mutmut]` in `pyproject.toml` (FR-002).
- Es führt je Mutant nur die Tests aus, die die mutierte Funktion erreichen. Ergebnisse bleiben zwischen Läufen erhalten und werden nur für geänderte Funktionen neu bestimmt.
- Die Obergrenze liegt bei der nächsten Minor-Version, wie bei ruff: Neue Versionen bringen neue Mutationsarten und damit neue Überlebende.

Neue transitive Abhängigkeiten: `click`, `libcst`, `textual` (und deren Abhängigkeiten), `setproctitle`, unter Python < 3.11 `toml`. Sie kommen alle in `requirements-lock.txt`.

**Alternatives considered**:
- cosmic-ray: braucht eine eigene Sitzungsdatenbank und mehr Einrichtung, ohne Vorteil bei den Plattformen.
- mutatest: wird nicht mehr gepflegt.
- mutmut 2: anderes Ausführungsmodell und langsamer, keine Vorteile.

## R2 Konfiguration und Arbeitsordner

**Decision**:

```toml
[tool.mutmut]
source_paths = ["src/"]
only_mutate = [
    "src/cmd_partitionscout/partition_table.py",
    "src/cmd_partitionscout/disk_set.py",
    "src/cmd_partitionscout/dev_block.py",
]
also_copy = ["test_data/", "tools/", "docs/", "requirements-lock.txt"]
pytest_add_cli_args_test_selection = [
    "tests/",
    "--deselect", "tests/test_vice_testdata_units.py::test_tool_needs_only_the_standard_library",
]
```

Der Arbeitsordner ist der Standard `mutants/`. Er kommt in `.gitignore` und in `extend-exclude` von ruff. mypy prüft nur die ausdrücklich genannten Dateien, pytest nur `tests/`; beide betrifft der Ordner also nicht (FR-004).

**Rationale**:
- mutmut kopiert `src/` und `tests/` nach `mutants/` und führt die Tests dort aus. Ohne `also_copy` fehlen den Tests die Abbilder (`test_data/`), der Testdaten-Generator (`tools/`, Import über `pythonpath = ["."]`), `docs/OFFENE_PUNKTE.md` (Katalogtest von Spec 025) und `requirements-lock.txt` (Lock-Test).
- `test_tool_needs_only_the_standard_library` liest den Quelltext der App-Module und findet dort den Import, den mutmut einbaut (`mutmut.mutation.trampoline`). Der Test sagt nichts über das Verhalten der drei Module. Er wird deshalb nur im Mutationslauf ausgelassen und läuft in `python -m tools.check` weiter.
- Erweiterung auf weitere Module: einen Eintrag in `only_mutate` ergänzen (FR-012).

**Alternatives considered**: nur die Tests der drei Module auswählen. Abgelehnt, weil Tests der Ansichten und des Analyse-Logs Mutanten töten, die die Modultests übersehen.

## R3 Parallele Testsitzungen und Temp-Ordner

Das ist der wichtigste Befund der Probeläufe.

**Beobachtung**:
- mutmut startet für jeden Mutanten eine eigene pytest-Sitzung, auf 12 Kernen bis zu 12 gleichzeitig. Alle Sitzungen nutzen denselben Temp-Wurzelordner von pytest (`/tmp/pytest-of-<user>`).
- Eine ganze Sitzung belegt etwa 1,9 GB, vor allem durch 32-MB-Kopien echter Abbilder, die mit `shutil.copyfile` bzw. `write_bytes` nicht sparse geschrieben werden.
- Lauf 1 brach an der Quote ab. Lauf 2 (sparse Kopien, `tmp_path_retention_policy=none`) ging durch: 2529 Mutanten in 3 Minuten, nur 7 Überlebende, dazu 3 „segfault“ und 13 „suspicious“.
- Einzeln wiederholt **überlebten** die drei „segfault“-Mutanten, und die „suspicious“-Mutanten wurden getötet. Ein Lauf mit `process_isolation = "forkserver"` lieferte andere Mengen (32 „suspicious“, 3 Zeitüberschreitungen bei Mutanten, die sonst überleben).
- Ursache: Die parallelen Sitzungen räumen sich gegenseitig Temp-Ordner weg. Dabei schlagen Tests fehl, und mutmut zählt den Mutanten als **getötet**. Die schnellen Läufe mit 7 Überlebenden waren deshalb falsch zu gut.
- Mit getrennten Temp-Ordnern je Sitzung (siehe Decision) ergab der Lauf 397 Überlebende. Stichproben bestätigen sie: Einen Überlebenden (`decode_petascii__mutmut_2`, `.rstrip(b"\x00")` → `.rstrip(None)`) von Hand in eine Kopie eingebaut, lässt alle 1044 Tests grün.

**Decision**: Die Testinfrastruktur sorgt unter mutmut (Umgebungsvariable `MUTANT_UNDER_TEST`, die mutmut in jeder Testsitzung setzt) für Trennung und frühes Aufräumen. Im normalen Testlauf ändert sich nichts.
1. `pytest_configure` in `tests/conftest.py`: eigener `basetemp` je Sitzung (`tempfile.mkdtemp(prefix="mutant-")`), sofern keiner angegeben ist.
2. `pytest_unconfigure`: diesen Ordner am Sitzungsende löschen.
3. autouse-Fixture: `tmp_path` eines Tests gleich nach dem Test löschen. Den Pfad vor `yield` holen, nach dem Abbau von `tmp_path` ist er nicht mehr erreichbar.
4. `real_images.copy_sparse(source, target)`: kopiert mit `_write_sparse`. Sie ersetzt `shutil.copyfile` und `write_bytes(read_bytes())` für echte Abbilder in `tests/conftest.py`, `tests/mutations.py` und `tests/test_mutations.py`. Das halbiert den Platz einer vollständigen normalen Sitzung (1,9 → 1,0 GB) und hilft auch `python -m tools.check`.

Ergebnis: Der Platz in den Temp-Ordnern lag während des ganzen Laufs bei höchstens 775 MB, statt über 10 GB. `/tmp` bleibt deshalb Ablageort, und eine Umleitung über `TMPDIR` ist nicht nötig.

**Alternatives considered**:
- `--max-children` begrenzen: senkt nur den Platz, nicht die Kollisionen.
- `process_isolation = "forkserver"`: viermal langsamer (9,5 min), Kollisionen bleiben.
- `TMPDIR` in den Projektordner umlenken: nach 1 bis 3 unnötig.

**Gegenprobe (T030)** am 17.12.2026 nach dem vollständigen Lauf (T031): je Modul 10 getötete Mutanten, zufällig gewählt mit `random.seed(30)`, in einer Wegwerf-Kopie des Projekts im Scratch-Ordner mit `mutmut apply` eingebaut, dann `pytest -q -x` mit `PYTHONPATH` auf die Kopie (sonst hätte die editierbare Installation die Originalquellen geladen). Alle 30 Suiten waren rot, die unveränderte Kopie grün (1149 Tests). Geprüft wurden:
- partition_table: `read_partition_table` 52, 123, 85, 90, 108, 173, 163; `cmd_sectors_to_bytes` 3; `find_partition_table_location` 9; `decode_petascii` 14
- disk_set: `lun_suffix_letter` 1; `build_disk_layouts` 162, 113, 262, 105, 186; `build_disk_segments` 2, 65; `_outside_drive_map` 4; `_pieces` 22
- dev_block: `build_drive_rows` 85; `_slots` 60; `_os_entry` 198, 116, 249, 279; `_parameter_fields` 280, 338, 335; `DevBlockField.__post_init__` 12

## R4 Qt und `fork`

**Decision**: Standard `process_isolation = "fork"` beibehalten.

**Rationale**: Mit getrennten Temp-Ordnern (R3) traten keine „segfault“- und keine „suspicious“-Ergebnisse mehr auf. Die Qt-Tests setzen `QT_QPA_PLATFORM=offscreen` selbst. Unter Windows nutzt mutmut ohnehin `spawn`.

## R5 Laufzeit

Mit getrennten Temp-Ordnern (R3) dauert ein vollständiger Lauf über die drei Module 1186 s, also knapp 20 min (2,3 Mutanten/s, 12 Kerne). Die schnellen Läufe aus R3 waren nur schnell, weil Tests früh fehlschlugen. Neue Tests verlängern den Lauf etwas. SC-004 (höchstens 30 min) ist voraussichtlich erreichbar. Spätere Läufe testen nur Mutanten in geänderten Funktionen neu und sind deutlich kürzer.

## R6 Ausgangslage

Lauf mit R2 und R3, alle drei Module:

| Modul | Mutanten | getötet | Zeitüberschreitung | überlebt | ohne Test |
|---|---:|---:|---:|---:|---:|
| `partition_table.py` | 425 | 368 | 1 | 56 | 0 |
| `disk_set.py` | 964 | 877 | 0 | 87 | 0 |
| `dev_block.py` | 1140 | 885 | 0 | 254 | 1 |
| **zusammen** | **2529** | **2130** | **1** | **397** | **1** |

Grobe Einteilung der 397 Überlebenden nach der Codeänderung:

| Art | Anzahl | davon `dev_block` |
|---|---:|---:|
| Text verändert (`XX…XX`, Groß-/Kleinschreibung) | 95 | 77 |
| Text durch `None` ersetzt | 34 | 31 |
| Wert oder Argument durch `None` ersetzt | 81 | 42 |
| Zahl verändert | 61 | 35 |
| Vergleich verändert (`<` ↔ `<=` usw.) | 22 | 2 |
| sonstiges (Methodenaufrufe, Bedingungen, Schlüsselwörter) | 104 | 67 |

Überlebende je Funktion:

| Modul | Funktion (Überlebende) |
|---|---|
| `partition_table.py` | `read_partition_table` (24), `decode_petascii` (14), `entry_decision` (9), `find_partition_table_location` (6), `_read_next_sector_offset` (3) |
| `disk_set.py` | `build_disk_segments` (18), `build_disk_layouts` (16), `partition_placements` (16), `deleted_ranges` (14), `split_partitions` (11), `read_drive_map` (5), `available_end_blocks` (3), `lun_suffix_letter` (2), `find_lun_files` (1), `_outside_drive_map` (1) |
| `dev_block.py` | `_parameter_fields` (95), `DevBlock.summary_fields` (72), `_os_entry` (52), `build_drive_rows` (18), `_host_mask` (5), `_ascii` (4), `_slots` (3), `DevBlockField.__post_init__` (2), `_join` (1), `parse_dev_block` (1), `read_config_block` (1) |

Bestätigt im Projekt nach Phase 2 (T011, 17.12.2026, 1207 s bei gleichzeitigen Testläufen): genau dieselben Zahlen, keine „segfault“ oder „suspicious“.

Ohne Test ist `DevBlock.byte`: Nichts in `src/`, `tests/` oder `tools/` ruft die Methode auf.

## R7 Texte für den Anwender

**Decision**: Texte, die Oberfläche oder Analyse-Log zeigen (Feldnamen, Werte, Tooltips, Hinweise), gelten als Verhalten und werden geprüft, nicht ausgenommen. Bei Listen mit vielen Texten (Felder und Zeilen des Konfigurationsblocks in `dev_block.py`, `DiskNote`-Texte in `disk_set.py`) geschieht das mit **Vergleichsdateien**: Ein Test erzeugt für ausgewählte echte Abbilder die vollständige Liste als JSON und vergleicht sie mit einer eingecheckten Datei unter `tests/snapshots/`. Fehlt die Datei oder ist die Umgebungsvariable `CMD_PS_UPDATE_SNAPSHOTS=1` gesetzt, schreibt der Test sie und schlägt fehl. So prüft ein Mensch jede neue oder geänderte Datei im git-Diff. Einzelne Texte prüfen gezielte Tests mit `==`.

**Rationale**: Ein falscher Tooltip oder Hinweis ist für den Anwender ein Fehler. Eine Vergleichsdatei tötet viele Text-Mutanten auf einmal und macht spätere Textänderungen im Diff sichtbar. Die Texte von Hand in Tests abzuschreiben wäre doppelte Pflege ohne Mehrwert.

**Alternatives considered**:
- `disable_mutation_types = ["string"]`: würde auch Mutanten in Byte-Konstanten und Schlüsseln ausschalten (z. B. `b"\x00"` in R3).
- `do_not_mutate_patterns` für `tooltip=`: Ausnahme ohne Begründung im Einzelfall, verstößt gegen FR-007.

## R8 Ausnahmen für äquivalente Mutanten

**Decision**: Kommentar am Zeilenende im Format `# pragma: no mutate (equivalent: <reason>)`, Begründung englisch (CLAUDE.md). Ein Test prüft, dass jedes `pragma: no mutate` in den drei Modulen eine Begründung nach `equivalent:` hat und dass es keine Block- oder Bereichsform gibt (`block`, `start`, `end`).

**Rationale**:
- mutmut wertet nur das erste Wort nach `no mutate` aus. `(equivalent:` gilt als Ausnahme einer einzelnen Zeile.
- Die Markierung steht an der Stelle im Code, überlebt Umnummerierungen der Mutanten und fällt beim Lesen auf.
- Einschränkung: mutmut nimmt **alle** Mutanten der Zeile aus, nicht nur den äquivalenten. Ausnahmen kommen deshalb nur an Zeilen, deren übrige Mutanten getötet werden. Notfalls wird die Zeile so umgebrochen, dass der äquivalente Teil allein steht.
- Ausgenommene Mutanten erzeugt mutmut gar nicht erst. Für FR-005 zählt `tools/mutation.py` die Ausnahmen je Modul aus dem Quelltext.

**Alternatives considered**: eine Liste der Mutantennamen mit Begründung. Abgelehnt, weil die Namen (`…__mutmut_25`) sich bei jeder Änderung der Funktion verschieben.

## R9 Ein Befehl und die Zusammenfassung

**Decision**: neues Skript `tools/mutation.py`, aufgerufen mit `python -m tools.mutation [Muster]`, nach dem Vorbild von `tools/check.py`:
1. startet `python -m mutmut run [Muster]` mit derselben Python-Umgebung, im Projektordner;
2. liest danach die Ergebnisdateien `mutants/**/*.py.meta` (`exit_code_by_key`) und ordnet die Exit-Codes mit `mutmut.stats.status_by_exit_code` zu;
3. gibt je Modul eine Tabelle aus (getötet, Zeitüberschreitung, überlebt, ohne Test, verdächtig, ausgenommen) und listet die Überlebenden mit dem Hinweis auf `mutmut show <Name>`;
4. gibt 0 nur zurück, wenn kein Mutant überlebt, ohne Test, verdächtig, abgestürzt oder ungeprüft ist. Zeitüberschreitung zählt als getötet (Spec, Edge Cases).

Texte der Ausgabe sind deutsch, wie bei `tools/check.py`.

**Rationale**: `mutmut run` gibt auch mit Überlebenden 0 zurück und zeigt keine Zahlen je Modul. Das Skript liefert FR-005 und einen prüfbaren Abschluss für SC-001. Es läuft unter allen drei Plattformen, weil es nur Python nutzt.

**Alternatives considered**: nur `mutmut run` und `mutmut results` dokumentieren. Das ist kein einzelner Befehl mit Ergebnis je Modul, und die Ausnahmen wären nicht gezählt.

## R10 Analyse-Log

**Decision**: nicht betroffen (FR-011). Die neuen Tests ändern die Auswertung nicht. `DevBlock.byte` zu entfernen ändert nichts am Verhalten. Deckt ein Überlebender einen echten Fehler auf, wird für diesen Bugfix nach CLAUDE.md geprüft, ob das Log mitgezogen werden muss.

## R11 Toter Code

**Decision**: `DevBlock.byte` wird entfernt (Spec FR-006). Weitere Mutanten „ohne Test“, die im Verlauf auftauchen, werden genauso behandelt, wenn nichts den Code aufruft.

## Ausgangslage Testsuite (T001)

`python -m tools.check` am 17.12.2026 vor Beginn der Umsetzung: ruff, mypy und pytest grün, 1044 Tests, pytest 35,2 s, gesamt 35,3 s.

## Befunde (T029)

**Echte Fehler**: keine. Kein Überlebender zeigte ein falsches Ergebnis für Anwender, Log oder Ergebnisobjekte. Das Analyse-Log bleibt deshalb unverändert (R10).

**Verhaltensneutrale Änderungen in `src/`** (FR-006). Alle betreffen Code, der das Ergebnis nicht beeinflusst und deshalb Mutanten erzeugte, die kein Test töten konnte:

| Modul | Änderung | Warum ohne Wirkung |
|---|---|---|
| partition_table | Zweig für `A`–`Z` in `decode_petascii` entfernt | Lieferte dasselbe Zeichen wie der allgemeine latin-1-Zweig |
| partition_table | Größenprüfung `configuration_offset + 0xE8 > file_size` in `find_partition_table_location` entfernt | Ein zu kurzes Lesen am Dateiende führt schon zum selben Ergebnis |
| partition_table | Prüfung `next_sector_offset < 0 or … + 256 > file_size` in der Verkettung entfernt | Ebenso: das kurze Lesen beendet die Kette mit derselben Meldung |
| partition_table | `if len(raw_entry) != 32: continue` entfernt | Die Tabelle wird in ganzen 32-Byte-Einträgen gelesen |
| partition_table | Feldgrenzen als Konstanten `NAME_BYTES`, `START_BYTES`, `SIZE_BYTES`; Helfer `_big_endian` | Isoliert die äquivalenten Mutanten auf je eine Zeile mit begründeter Ausnahme |
| disk_set | Größenprüfung in `read_drive_map` entfernt (die Prüfung auf negativen Start bleibt) | Kurzes Lesen liefert dasselbe `None` |
| disk_set | Schleife in `build_disk_layouts` auf `cursor = max(cursor, start + file_blocks(key))` verkürzt | Grenzen, Folgeeintrag und Bereich gingen nicht in das Ergebnis ein |
| disk_set | Filter auf erreichende Partitionen entfernt | Nicht erreichende Partitionen ändern das Maximum nicht |
| disk_set | Helfer `_pieces` für `split_partitions` und `deleted_ranges`; `None`-Prüfung und Stellvertreter-`PartitionEntry` entfallen | Dieselbe Aufteilung, nur an einer Stelle |
| disk_set | `partition_placements` vereinfacht (`parts_by_disk.get`, Bedingungen auf `x_from_blocks is not None`) | Die übrigen Bedingungen waren durch diese schon erfüllt |
| disk_set | `clip_end` in `build_disk_segments` entfernt, Teile werden auf `display_blocks` begrenzt; Abfrage auf Teile hinter dem Ende entfernt | Teile kommen immer aus `split_partitions`: Sie bleiben im eigenen Bereich, und der letzte Datenträger ist so lang wie die hineinreichenden Partitionen |
| disk_set | Lücken in `build_disk_segments` ohne Vorbedingung angefügt; `file_end` aus `max(…)` für fehlende Bereiche entfernt | `add` lässt leere Bereiche aus; `unstored_end` ist nie kleiner als `file_end` |
| disk_set | Sortierschlüssel in `_pieces` ist der Start des Datenträgers | Die Teile liegen in getrennten Bereichen |
| disk_set | `partition_placements` prüft nur noch `partition is None` statt zusätzlich die Art | Nur Partitionssegmente tragen eine Partition |
| disk_set | `find_lun_files` liest `stat` direkt statt `is_file()` und danach `stat()` | Gleiche Auswahl; der Fehlerzweig ist jetzt erreichbar und getestet |
| dev_block | `DevBlock.byte` entfernt (R11) | Wurde nirgends aufgerufen |
| dev_block | Größenprüfung in `read_config_block` entfernt (die Prüfung auf negativen Start bleibt) | Kurzes Lesen liefert dasselbe `None` |
| dev_block | Helfer `_big_endian` für Lage, Prüfsumme und Tabellensektor | Isoliert den äquivalenten Mutant der Bytereihenfolge |
| dev_block | Einzelbytes der Geräteparameter über `byte(offset)` statt `part(offset, 1)[0]`; Rest des OS-Eintrags als `data[0x20:]`, Erkennungscode als letzte 8 Bytes | Längere Slices am Ende eines Eintrags oder des Blocks lieferten dieselben Bytes |
| dev_block | `DevBlockField.__post_init__` ohne `length > 0` | Länge 0 ergibt ohnehin keine Byte-Offsets |
| dev_block | Tabellenende in `summary_fields` direkt aus dem Slot der Endmarke statt `table_end_block or 0` | Mit Endmarke ist der Wert nie `None` |
| dev_block | Tooltip-Notizen in `build_drive_rows` direkt an `_join`; Dateigröße für Datenträger außerhalb der Laufwerkstabelle ohne `missing`-Abfrage | Gleicher Text; solche Datenträger haben immer eine Datei |

**Ausnahmen** (`# pragma: no mutate (equivalent: …)`) stehen mit ihrer Begründung direkt in der Zeile; `tests/test_mutation_tool.py` prüft ihre Form.

## Ergebnis (T031)

Vollständiger Lauf am 17.12.2026 nach `rm -rf mutants`, Linux, 12 Kerne: Exit-Code 0, 612 s (10 min 12 s).

| Modul | getötet | Zeit | überlebt | ohne Test | verdächtig | ungeprüft | ausgenommene Zeilen |
|---|---|---|---|---|---|---|---|
| partition_table | 334 | 1 | 0 | 0 | 0 | 0 | 4 |
| disk_set | 880 | 0 | 0 | 0 | 0 | 0 | 1 |
| dev_block | 1072 | 0 | 0 | 0 | 0 | 0 | 2 |
| zusammen | 2286 | 1 | 0 | 0 | 0 | 0 | 7 |

Ausgangslage (R6) waren 2529 Mutanten mit 397 Überlebenden und einem ohne Test. Es sind weniger Mutanten, weil Code ohne Wirkung entfernt wurde (Befunde). Ausgenommen sind 7 Zeilen. Selbst wenn jede davon so viele Mutanten trüge wie die meisten anderen Zeilen (höchstens drei), blieben es je Modul unter 5 % (SC-002). `git status --short` zeigt nach dem Lauf nur eigene Änderungen, `mutants/` wird ignoriert (SC-006). `python -m tools.check` danach: 1150 Tests bestanden, 1 übersprungen, 35,8 s gegenüber 35,3 s vorher (SC-005).
