# Data Model: Altes System unter neuem System (Spec 026)

## Werkzeug (`tools/vice_testdata/`)

### ScenarioInstall (neu, `scenario.py`)

| Feld | Typ | Regel |
|------|-----|-------|
| `start_block` | int | 0–32640, Vielfaches von 128, Startblock + 2048 ≤ Plattenblöcke (wie Spec 023) |
| `steps` | tuple[ScenarioStep, …] | aus `[[install.partition]]` oder `[[install.step]]`, gleiche Regeln wie auf oberster Ebene |
| `partitions` / `deleted` | wie bei `Scenario` | Endzustand dieser Installation |
| `clear_below` | bool | Vorgabe `True`; `False` nur bei der zweiten Installation mit `reinstall` und `start_block > 0` |
| `expect_error` | str \| None | nur zweite Installation mit `reinstall`; dann keine Schritte |

### Scenario (erweitert)

| Feld | Typ | Regel |
|------|-----|-------|
| `install_mode` | `"compose"` \| `"reinstall"` \| None | Pflicht genau dann, wenn `[[install]]` vorhanden |
| `installs` | tuple[ScenarioInstall, …] | genau 2; Startblock der zweiten > Startblock der ersten |

Prüfung beim Laden (Fehler mit Datei, Feld, Grund, Exit-Code 2, vor VICE):

- `[[install]]` zusammen mit `start_block`, `[[partition]]`, `[[step]]`, `[[drive]]`, `drives_before_steps` oder `delete_fails` auf oberster Ebene → Fehler
- nicht genau zwei Einträge → Fehler; zweiter Startblock ≤ erster → Fehler
- `install_mode` fehlt oder unbekannt → Fehler; `install_mode` ohne `[[install]]` → Fehler
- `clear_below` oder `expect_error` bei `compose` oder an der ersten Installation → Fehler
- `expect_error` mit Schritten → Fehler; `clear_below = false` bei Startblock 0 → Fehler

Abgeleitet: `partitions` des Szenarios = Partitionen, die laut Vorversuch sichtbar sind: bei `compose` die der **ersten** (unteren) Installation (R4), bei `reinstall` mit `expect_error` keine. `install_start_block` = Startblock der ersten Installation.

Bestehende Felder und Eigenschaften bleiben unverändert. Ohne `[[install]]` sind `installs = ()` und `install_mode = None`.

### Settings (erweitert, `config.py`)

`click_install_item: tuple[int, int]`, Vorgabe (185, 562), Schlüssel `[click] install_item`, Umgebungsvariable nach dem bestehenden Muster.

### Evaluation (erweitert, `evaluate.py`)

`further_x_blocks: tuple[int, ...]` aus `CmdHdSearchResult`. Es geht in den Vergleich vor und nach dem Scrubben ein.

### Scrub-Bereiche (`scrub.py`)

- Behalten: Konfigurationsblock und Tabellensektoren des gewählten Systems (wie bisher), dazu für jede weitere Signatur X deren Konfigurationsblock (`X·512 + $400 … $600`) und die Sektoren ihrer Partitionstabelle (Kette ab X). Ist diese Tabelle nicht lesbar (z. B. bei abgebrochener Installation, research R3), bleibt nur der Konfigurationsblock erhalten, ohne Fehler.
- Nullen: `0 … Ende des obersten Systems`. Ende eines Systems = Ende der gültigen Systempartition, sonst `(X + 144)·512`.
- Für Abbilder mit einer Signatur und gültiger Systempartition bleibt alles wie bisher (byte-gleich).

### Sollwerte (`expected.json`, erweitert)

`scenario_values` bekommt bei Szenarien mit Installationen:

```json
"install_mode": "compose",
"installs": [
  {"start_block": 384},
  {"start_block": 4096}
]
```

bei `reinstall` an der zweiten Installation zusätzlich `"clear_below": false` und gegebenenfalls `"expect_error": "WRITE ERROR 4"`. Ohne Installationen fehlen beide Schlüssel, bisherige Dateien bleiben byte-gleich. `c64.partitions` ist bei abgebrochener Installation die tatsächlich gelesene Liste (voraussichtlich leer, D7).

## Anwendung (`src/cmd_partitionscout/`)

### CmdHdSearchResult (erweitert, `dhd_analysis.py`)

| Feld | neu | Bedeutung |
|------|-----|-----------|
| `x_blocks`, `candidate_lba`, `signature_offset_bytes`, `relative_position` | – | erste Signatur, unverändert |
| `further_x_blocks` | ja | alle weiteren Stellen X mit Signatur, aufsteigend; Vorgabe `()` |

`signature_candidates(file_size)`: alle Stellen X (0, 128, …), an denen die Signatur noch in die Datei passt.

### DiskNote „further_signature“ (`disk_set.py`)

| Feld | Wert |
|------|------|
| `kind` | `"further_signature"` |
| `short` | `"weitere Signatur"` |
| `detail` | `"Weitere CMD-HD-Signatur bei X = {x} (Datei ${offset:06X}); HD-DOS benutzt sie nicht, es nimmt die erste ab X = 0."` |
| `warning` | `True` |

Nur am Datenträger ID 0/LUN 0, einer je weiterer Signatur, nach den bisherigen Notizen. `build_disk_layouts(lun_files, drive_map, partitions=(), further_signatures=())`.

### Analyse-Log, Schritt 4 „CMD-HD-Signatur suchen“

Reihenfolge der Einträge:

1. Erklärung (wie bisher)
2. Stellen vor dem Treffer ohne Signatur (wie bisher, einzeln oder zusammengefasst)
3. Treffer (wie bisher, Info, Sprungziel Signaturfeld)
4. neu, je weiterer Signatur: Hinweis „Stelle X = {x}: weitere Signatur. HD-DOS benutzt sie nicht, es nimmt die erste ab X = 0.“, Werte `Datei $…`
5. neu: Info „Stellen X = {a} bis X = {b} ({n} Stellen) hinter dem Treffer geprüft – keine weitere Signatur.“; die Spanne umfasst alle Stellen hinter dem Treffer, auch die mit weiterer Signatur. Gibt es weitere, endet der Text mit „außer der genannten“ bzw. „außer den genannten keine weitere Signatur.“; bei nur einer Stelle „Stelle X = {a} hinter dem Treffer geprüft – …“; entfällt, wenn hinter dem Treffer keine Stelle mehr liegt
6. Ergebnis wie bisher, bei weiteren Signaturen ergänzt um „; dahinter {n} weitere Signatur(en), die HD-DOS nicht benutzt“

Stufe des Schritts: Hinweis, sobald es eine weitere Signatur gibt.

Im Schritt „Datenträger anordnen“ erscheint der `DiskNote` als „Datenträger 0: {detail}“ (Stufe Hinweis), wie alle Notizen.

`GLOSSARY` neu: „weitere Signatur“, also eine CMD-HD-Signatur hinter der ersten. HD-DOS bootet von der ersten, weitere stammen meist von einer früheren Installation.
