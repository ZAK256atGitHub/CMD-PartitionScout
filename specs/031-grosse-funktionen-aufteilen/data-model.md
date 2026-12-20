# Data Model: Große Funktionen aufteilen

**Feature**: [spec.md](spec.md) · **Research**: [research.md](research.md)

Das Feature ändert keine fachlichen Daten. Neu sind nur nicht öffentliche Zwischenobjekte im Code und eingecheckte Vergleichsdateien für die Tests.

## Zwischenobjekte im Code (nicht öffentlich)

### `_DiskPlace` (`disk_set.py`, R2)

Lage eines Datenträgers während `build_disk_layouts`, Eingabe für `_disk_notes`.

| Feld | Typ | Bedeutung |
|---|---|---|
| `key` | `tuple[int, int]` | ID/LUN |
| `item` | `LunFile \| None` | Datei, `None` wenn sie fehlt |
| `name` | `str` | Dateiname (auch für eine fehlende Datei) |
| `start` | `int` | Startblock |
| `blocks` | `int` | Blöcke der Datei, 0 wenn sie fehlt |
| `end` | `int \| None` | Ende des eigenen Bereichs |
| `display` | `int` | angezeigte Blöcke |

Unveränderlich (`frozen`), entsteht einmal je Datenträger in der Schleife von `build_disk_layouts`. `DiskLayout` (öffentlich) bleibt unverändert.

### `_ScenarioBuild` (`tools/vice_testdata/build.py`, R6)

Zustand eines Szenario-Baus, vorher lokale Variablen von `build_scenario`.

| Feld | Bedeutung | Regel |
|---|---|---|
| `settings`, `scenario`, `xserver`, `diag`, `out`, `today` | Eingaben von `build_scenario` | unverändert durchgereicht |
| `steps` | `_Steps` für Zeilen mit Dauer | wie bisher |
| `warnings` | Liste der Warnungen | Reihenfolge wie bisher |
| `raw`, `side` | Arbeitsdatei und Ordner der LUN-Dateien | wie bisher |
| `session` | zuletzt gestartete `ViceSession` | nach dem Lesen des Laufwerksstatus `None`; im Fehlerfall wird diese Sitzung beendet |
| `drive_table` | zuletzt gelesene Laufwerkstabelle | `None` ohne Laufwerke |
| `version` | VICE-Version der Installation | |
| `before`, `total` | Laufwerke vor den Partitionsschritten bzw. alle mit `in_table` | wie bisher |

## Vergleichsdateien (eingecheckt, `tests/snapshots/`)

Format und Ablauf wie in Spec 030 (`tests/snapshots.py`): JSON, sortierte Schlüssel, bei fehlender Datei oder `CMD_PS_UPDATE_SNAPSHOTS=1` neu geschrieben, der Test schlägt dann trotzdem fehl.

### `analysis_log-<fall>.json` (R4)

| Schlüssel | Inhalt |
|---|---|
| `log` | `jsonable(log)`: Dateiname, Zeitpunkt (fest), Erfolg, alle Schritte mit Nummer, Titel, Ergebnis, Werte, Stufe, übersprungen, Erklärungen und Einträge (Nummer, Stufe, Text, Werte, Sprungziel, Erklärungen) |
| `text` | `log_to_text(log)` als Liste von Zeilen |
| `markdown` | `log_to_markdown(log)` als Liste von Zeilen |

`<fall>`: Name des echten Szenarios (18), `abgebrochen-<grund>` für abgebrochene Öffnungen, `synthetisch-<grund>` für die nachgebauten Fälle.

### `build-<szenario>.json` (R5)

| Schlüssel | Inhalt |
|---|---|
| `calls` | Aufrufe der HD-Tools-Attrappen in Reihenfolge (`install_dos`, `create_partition`, …) |
| `drive_calls` | Eintragen und Entfernen von Laufwerken mit ID/LUN und Slot |
| `sessions` | je gestartete Sitzung: Abbild (Dateiname), `system_disk`, ob `quit` aufgerufen wurde |
| `lines` | alle Ausgabezeilen, Dauer normiert zu `<t>` |
| `result` | `BuildResult` ohne `diag`: Status, Meldung, Warnungen |

### `scenarios.json` (R5)

`jsonable(load_all())`: alle Szenario-Dateien als geprüfte `Scenario`-Objekte.

## Zustandsübergänge

Keine neuen. Der Ablauf des Generators (Modul-Docstring von `build.py`: geprüft → installiert → Laufwerke eingetragen → angelegt → ausgelesen → gescrubbt → verglichen → abgelegt) bleibt gleich; `_ScenarioBuild` hat je Abschnitt eine Methode.
