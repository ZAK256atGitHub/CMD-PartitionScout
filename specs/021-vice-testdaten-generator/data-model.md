# Data Model: Testdaten-Generator mit VICE

Alle Typen sind unveränderliche Dataclasses (`frozen=True`), außer den Prozess- und Sitzungsobjekten. Die Dateiformate stehen in [contracts/files.md](contracts/files.md).

## Settings (`config.py`)

| Feld | Typ | Quelle | Regel |
|---|---|---|---|
| `x64sc` | Path | `[vice] x64sc` | ausführbar |
| `vice_version_expected` | str | fest „3.9“ | Abweichung → Warnung |
| `user_rom_dir` | Path | `[vice] user_rom_dir` | enthält die ROM-Dateien aus R12 |
| `system_disk` | Path | `[hd_system] system_disk` | Datei vorhanden |
| `system_disk_drive_type` | int | `[hd_system] system_disk_drive_type` | 1541 oder 1581 |
| `xvfb` | Path | `[paths] xvfb`, Vorgabe aus `PATH` | ausführbar |
| `workdir` | Path | `[paths] workdir` | wird bei Bedarf angelegt; liegt nicht im Repo |
| `click_drive_led` | (int, int) | `[click] drive_led`, Vorgabe (327, 643) | innerhalb 1024×768 |
| `click_config_item` | (int, int) | `[click] config_item`, Vorgabe (185, 535) | innerhalb 1024×768 |
| `repo_root` | Path | Lage des Pakets | Ziel `test_data/real/` |

Für jedes Feld gilt dieselbe Reihenfolge: zuerst die Umgebungsvariable `CMDPS_VICE_<ABSCHNITT>_<SCHLÜSSEL>`, dann die Datei, dann die Vorgabe. `~` wird aufgelöst. Ist ein Pfad `workdir` oder Rohabbild-Ordner innerhalb von `repo_root`, ist das ein Fehler (FR-024).

`settings_from_dict(data, env)` prüft und baut die `Settings` ohne `tomllib`. `load_settings(path, env)` importiert `tomllib` erst beim Aufruf und ruft dann `settings_from_dict` auf.

`check_prerequisites(settings) -> list[Problem]` liefert eine leere Liste, wenn alles vorhanden ist (FR-005).

**Problem**:

| Feld | Typ | Regel |
|---|---|---|
| `what` | str | was fehlt, z. B. „CMD-HD-Boot-ROM“; nicht leer |
| `path` | Path oder None | erwarteter Ort; None bei Bibliotheken ohne festen Pfad |
| `hint` | str | Abhilfe, z. B. Schlüssel in der Einstellungsdatei; nicht leer |

## Scenario (`scenario.py`)

| Feld | Typ | Regel |
|---|---|---|
| `name` | str | = Dateiname ohne `.toml`; `[a-z0-9_]+` |
| `description` | str | nicht leer |
| `image_size_bytes` | int | Vielfaches von 512, > 0 |
| `disk_size_bytes` | int oder None | optional (`disk_size`), Vielfaches von 512, ≥ `image_size_bytes`; Plattengröße, die VICE per `-drive8fixedsize` meldet, während die Datei `image_size_bytes` groß bleibt (Szenario „hinter Dateiende“, research.md R13) |
| `partitions` | tuple[ScenarioPartition, …] | Reihenfolge = Reihenfolge des Anlegens |
| `expected_hints` | tuple[str, …] | Teiltexte der Log-Einträge der Stufe „Hinweis“, die die Anwendung zeigen soll; je erwartetem Hinweis ein Text; Reihenfolge egal; leer erlaubt (FR-029a) |
| `expect_beyond_end` | bool | wenn wahr: letzte angelegte Partition muss über das Dateiende reichen (FR-008) |

**ScenarioPartition**: `number` (1–254, eindeutig), `name` (1–16 Zeichen, nur Zeichen, die HD-Tools annimmt: `A–Z 0–9 Leerzeichen . - _`), `type` (`native`, `1541`, `1571`, `1581`, `1581cpm`, `printbuffer`, `foreign`) und `blocks`. `blocks` ist nur bei `native` erlaubt und dort Pflicht, als Vielfaches von 256 und ≥ 256. Bei den übrigen Typen ergibt sich die Größe aus dem Typ.

`scenario_from_dict(data, name, source) -> Scenario` prüft und baut ein `Scenario` ohne `tomllib` und meldet Verstöße als `ScenarioError(datei, feld, grund)` (FR-009). `load_scenario(path)` importiert `tomllib` erst beim Aufruf und ruft dann `scenario_from_dict` auf.

## Directory listing / Expected (`expected.py`)

**C64Partition**: `number` (int), `name` (str), `type_text` (str, roh aus dem Verzeichnis).

**Expected**:

| Feld | Herkunft | Inhalt |
|---|---|---|
| `c64.drive_status` | C64 | z. B. `73, CMD HD DOS V1.92` |
| `c64.partitions` | C64 | Liste C64Partition in Listenreihenfolge |
| `scenario.partitions` | Szenario | angeforderte Nummer, Name, Typ, Blöcke |
| `scenario.expected_hints` | Szenario | wie im Szenario |
| `deviations` | Vergleich | Unterschiede Szenario ↔ C64 (z. B. gekürzter Name) |

`TYPE_TEXTS: dict[str, str]` ordnet jeden Typtext aus `$=P` dem Typnamen der Anwendung zu (`partition_model`/`partition_table`). Ein unbekannter Typtext löst einen Abbruch beim Erzeugen aus (R6).

`parse_basic_listing(ram: bytes, start=0x0801) -> tuple[C64Partition, …]` zerlegt die geladene Verzeichnisliste (R5). Die Kopfzeile und die Abschlusszeile („BLOCKS FREE“ bzw. Gegenstück) gehören nicht zur Liste.

## Evaluation (`evaluate.py`)

`evaluate(dhd_path) -> Evaluation`. Die Funktion hat dieselbe Schrittfolge wie `MainWindow._show_disk_set` und hält keine Sperren (R10).

| Feld | Inhalt |
|---|---|
| `x_blocks` | X oder `None` |
| `config_fields` | (Name, Wert) aller Felder des Konfigurationsblocks |
| `slots` | (Slot, Rohbyte, Status, Start) |
| `partition_status` | Status der Partitionstabelle |
| `partitions` | (Nummer, Name, Typ, Start, Größe, über Dateiende) |
| `disks` | (Dateiname, ID, LUN, Start, Länge, Hinweis-Kurztexte) |
| `log_entries` | (Stufe, Text, Werte) aller Schritte und Einträge |
| `table_sector_offsets` | Byte-Offsets der gelesenen Tabellensektoren (für die Erlaubnisliste) |
| `system_partition_end` | Byte-Offset des Endes der Systempartition |

`Evaluation` enthält keine Pfade und keine Zeitstempel. Gleichheit (`==`) ist das Kriterium für FR-023 und FR-027a.

## ZeroRange / ScrubResult (`scrub.py`)

- **ZeroRange**: `file` (Dateiname), `start` und `end` (Byte-Offsets, `end` exklusiv).
- **KeptRange**: dieselben Felder, dazu `what` (z. B. „Konfigurationsblock“, „Partitionstabelle Sektor 8“).
- **ScrubResult**: `zero_ranges`, `kept_ranges`, `sha256_before` und `sha256_after` je Datei.

Funktionen:

- `keep_list(evaluation, x_blocks) -> tuple[KeptRange, …]` bildet die Erlaubnisliste (R9).
- `scrub_generated(raw, dest) -> ScrubResult` nullt von Dateianfang bis Ende der Systempartition, ohne die Erlaubnisliste.
- `scrub_community(source_dhd, dest_dir) -> ScrubResult` nullt die ganze DHD-Datei ohne die Erlaubnisliste und alle LUN-Dateien vollständig. Die Fehlerfälle stehen in FR-027.

Zusammenhängende Nullbereiche werden zusammengefasst.

## ManifestEntry (`manifest.py`)

| Feld | Typ |
|---|---|
| `scenario` | str |
| `description` | str |
| `vice_version` | str (aus Monitor `$85`) |
| `created` | ISO-Datum; bleibt bei identischem Neuaufbau gleich (FR-025a) |
| `image` | Dateiname `<szenario>.dhd.xz` |
| `size_bytes` | Größe ungepackt |
| `sha256_raw` | Rohabbild |
| `sha256_scrubbed` | gescrubbtes Abbild (ungepackt) |
| `zero_ranges` | Liste `[start, end]` |
| `deviations` | aus `expected.json` übernommen |
| `rebuild_difference` | optional: abweichende Byte-Bereiche zur Vorfassung |

`Manifest`: `format` (1) und `scenarios` als Abbildung von Szenarioname auf ManifestEntry, sortiert geschrieben. Lesen und Schreiben ohne `tomllib`, damit es mit Python 3.10 funktioniert.

## Laufzeitobjekte (nicht persistent)

- **XServer** (`xdisplay.py`): Bildschirmnummer, Prozess. Methoden `screenshot(path)` und `click(x, y)`. Kontextmanager, der beim Verlassen aufräumt.
- **ViceSession** (`session.py`): Prozess, Monitor-Port, `Monitor`. Kontextmanager: Start mit Abbild(ern), `wait_ready()`, `type(text)`, `type_and_wait(text, expect, timeout)`, `screen()`, `read_memory()`, `quit()`. Beim Verlassen läuft `$BB`, sonst Beenden der Prozessgruppe.
- **Build-Ablauf** (`build.py`), Zustände je Szenario: `geprüft → installiert → angelegt → ausgelesen → gescrubbt → verglichen → abgelegt`. Jeder Fehler führt zu `fehlgeschlagen` mit Diagnose. Die Dateien in `test_data/real/` ändern sich nur beim Übergang nach `abgelegt`.
