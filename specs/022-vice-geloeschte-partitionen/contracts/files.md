# Contract: Dateiformate (Erweiterung von Spec 021)

Grundlage ist `specs/021-vice-testdaten-generator/contracts/files.md`. Das Manifest und das Abbild `.dhd.xz` ändern sich nicht.

## Szenario mit Schritten `tools/vice_testdata/scenarios/<name>.toml`

```toml
description = "Partitionen gelöscht (Mitte, Ende), Nummer wiederverwendet, neue Nummer"
image_size = "32 MiB"
expected_hints = []

[[step]]
action = "create"
number = 1
name = "ERSTE"
type = "1541"

[[step]]
action = "create"
number = 2
name = "MITTE"
type = "native"
blocks = 512

[[step]]
action = "delete"
number = 2
```

- `action`: `"create"` oder `"delete"`.
- Beim Anlegen gelten die Schlüssel und Regeln von `[[partition]]`.
- Beim Löschen ist nur `number` erlaubt. Den Namen ermittelt das Werkzeug aus den vorigen Schritten.
- Die Reihenfolge der `[[step]]`-Einträge ist die Reihenfolge der Ausführung.
- Eine Datei enthält entweder `[[partition]]` (bisheriges Format, nur Anlegen) oder `[[step]]`, nie beides.
- Die Prüfregeln stehen in [data-model.md](../data-model.md), Abschnitt „Prüfung beim Laden“. Fehler kommen vor dem Start von VICE und führen zu Exit-Code 2.

## Sollwerte `test_data/real/<name>.expected.json`

Bei Szenarien mit `[[partition]]` bleibt der Inhalt unverändert, byte-gleich zur bisherigen Fassung. Bei Szenarien mit `[[step]]`:

```json
{
  "format": 1,
  "scenario": "geloescht",
  "c64": { "source": "…", "drive_status": "…", "partitions": [ … nur belegte, aus $=P … ] },
  "scenario_values": {
    "partitions": [
      {"number": 1, "name": "ERSTE", "type": "1541"},
      {"number": 4, "name": "VIERTE", "type": "1571"},
      {"number": 2, "name": "NEU2", "type": "1581"},
      {"number": 6, "name": "NEU6", "type": "native", "blocks": 256}
    ],
    "steps": [
      {"action": "create", "number": 1, "name": "ERSTE", "type": "1541"},
      {"action": "delete", "number": 2, "name": "MITTE"}
    ],
    "deleted": [
      {"number": 3, "name": "DRITTE"},
      {"number": 5, "name": "LETZTE"}
    ],
    "expected_hints": []
  },
  "deviations": []
}
```

- `scenario_values.partitions`: belegt nach allen Schritten, in der Reihenfolge des Anlegens.
- `scenario_values.steps`: alle Schritte. Löschschritte enthalten den vom Werkzeug ermittelten Namen. Schlüssel ohne Wert (`type`, `blocks`) entfallen.
- `scenario_values.deleted`: am Ende gelöschte und nicht wieder belegte Nummern, aufsteigend.
- `c64` bleibt allein vom C64 (FR-007).
- Schreibregeln wie bisher: `ensure_ascii=False`, Einrückung 2, sortierte Schlüssel, Zeilenumbruch am Ende.
