# Contract: Dateiformate (Erweiterung von Spec 021–023)

Grundlage: `specs/021-vice-testdaten-generator/contracts/files.md`, Erweiterungen aus Spec 022 und 023. Kommandozeile unverändert.

## Szenario `tools/vice_testdata/scenarios/<name>.toml`

Neue optionale Tabellenliste `[[drive]]`, Reihenfolge = Reihenfolge in der Laufwerkstabelle:

```toml
description = "Zwei weitere Laufwerke in gemischter Reihenfolge, Partition über die Grenze"
image_size = "4 MiB"
expected_hints = []

[[drive]]
id = 1
lun = 0
size = "3 MiB"

[[drive]]
id = 0
lun = 1
size = "2 MiB"

[[drive]]
id = 6
lun = 7
size = "56 MiB"
in_table = false        # optional, Vorgabe true

[[partition]]
number = 1
name = "GRENZE"
type = "native"
blocks = 16384          # 8192 SCSI-Blöcke: ab Block 528 über das Ende von Laufwerk 0 (8192)
```

- `[[drive]]` ist mit `[[partition]]` und `[[step]]` kombinierbar, auch mit `start_block`.
- Neuer optionaler Schlüssel `drives_before_steps = n`: nur die ersten *n* Laufwerke mit `in_table` werden vor den Partitionsschritten eingetragen, die übrigen danach (HD-Tools 1.12 legt bei voller Laufwerkstabelle keine Partition an, research.md Nachtrag R4); `scenario_values.drives_before_steps` nur bei gesetztem Schlüssel.
- Neuer optionaler Schlüssel `delete_fails = true` (nur mit `[[step]]`, Löschschritte nur am Ende): Die Löschschritte ändern die Partitionstabelle nicht (Löschfehler über Laufwerksgrenzen, research.md Nachtrag R8). Der Generator erwartet dann die Partitionen von vor dem Löschen; `scenario_values.delete_fails` ist `true`.
- Prüfregeln: [data-model.md](../data-model.md), „Prüfung beim Laden“. Fehler vor dem Start von VICE, Exit-Code 2.

## Ablage `test_data/real/`

```text
viele_luns.dhd.xz
viele_luns.s01.xz
…
viele_luns.s67.xz
viele_luns.expected.json
manifest.json
```

## Manifest `test_data/real/manifest.json`

Einträge ohne LUN-Dateien bleiben byte-gleich. Mit LUN-Dateien kommt dazu:

```json
"lun_files": [
  {"image": "viele_luns.s01.xz", "size_bytes": 2097152, "sha256_raw": "…", "sha256_scrubbed": "…"}
]
```

Reihenfolge: ID/LUN aufsteigend.

## Sollwerte `test_data/real/<name>.expected.json`

Nur bei Szenarien mit `[[drive]]`:

```json
{
  "c64": {
    "drives": [[0, 0], [1, 0], [0, 1]],
    "…": "…"
  },
  "scenario_values": {
    "drives": [
      {"id": 1, "lun": 0, "size_bytes": 3145728, "in_table": true},
      {"id": 0, "lun": 1, "size_bytes": 2097152, "in_table": true}
    ],
    "…": "…"
  }
}
```

`c64.drives` enthält ID 0/LUN 0 als ersten Eintrag, so wie „add drive“ die Tabelle zeigt.

## Fortschritt von `build`

```text
  viele_luns: HD-DOS installiert (10.2 s)
    Laufwerk ID 3/LUN 5 (25 MiB) eingetragen [1/55] (12.8 s)
    …
  viele_luns: 55 Laufwerke eingetragen (11 min 40 s)
```
