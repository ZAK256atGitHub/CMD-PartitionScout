# Contract: Dateiformate (Erweiterung von Spec 021 und 022)

Grundlage sind `specs/021-vice-testdaten-generator/contracts/files.md` und `specs/022-vice-geloeschte-partitionen/contracts/files.md`. Manifest, Abbild `.dhd.xz` und Kommandozeile ändern sich nicht.

## Szenario `tools/vice_testdata/scenarios/<name>.toml`

Neuer optionaler Schlüssel auf oberster Ebene:

```toml
description = "Startblock 4096: unter dem System liegen 2 MiB Nullen"
image_size = "32 MiB"
start_block = 4096
expected_hints = []

[[partition]]
number = 1
name = "D41"
type = "1541"
```

- `start_block`: ganze Zahl, Vielfaches von 128, 0 bis 32640, höchstens Plattengröße in Blöcken − 2048. Fehlt der Schlüssel, gilt 384 wie bisher.
- Der Schlüssel ist mit `[[partition]]` und mit `[[step]]` kombinierbar.
- Fehler kommen vor dem Start von VICE und führen zu Exit-Code 2, z. B.:

```text
start_hoch.toml: start_block: 4100 ist kein Vielfaches von 128
klein.toml: start_block: 2048 lässt hinter dem System keine 2048 Blöcke frei (Platte: 4096 Blöcke)
```

## Sollwerte `test_data/real/<name>.expected.json`

Bei Szenarien ohne `start_block` bleibt der Inhalt byte-gleich. Bei Szenarien mit `start_block`:

```json
{
  "scenario_values": {
    "partitions": [ … ],
    "start_block": 4096,
    "expected_hints": []
  }
}
```

- `scenario_values.start_block`: der Startblock aus der Szenariodatei, gleich dem erwarteten X der Signatur.
- Schreibregeln wie bisher: `ensure_ascii=False`, Einrückung 2, sortierte Schlüssel, Zeilenumbruch am Ende.

## Fortschrittszeile von `build`

Unverändert bis auf die Installationszeile, die bei gesetztem Startblock den Wert nennt:

```text
  start_hoch: HD-DOS installiert, Startblock 4096 (14.1 s)
```

Ohne `start_block` bleibt die Zeile wie bisher.
