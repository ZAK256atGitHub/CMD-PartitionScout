# Contract: Dateiformate (Erweiterung von Spec 021–026)

Grundlage: `specs/024-vice-mehrere-luns/contracts/files.md`. Die Kommandozeile bleibt unverändert (`build <szenario>|--all`).

## Szenario `tools/vice_testdata/scenarios/luns_entfernt.toml`

Neu ist nur die Tabellenliste `[[remove_drive]]`.

```toml
description = "Wie luns_grenze, danach ID 1/LUN 0 mit add drive entfernt; .s10 bleibt daneben"
image_size = "4 MiB"
expected_hints = ["ID 1 / LUN 0 steht nicht in der Laufwerkstabelle"]

[[drive]]
id = 1
lun = 0
size = "3 MiB"

[[drive]]
id = 0
lun = 1
size = "2 MiB"

# [[partition]] wie luns_grenze: GRENZE, D81, ZWEITE, D41

[[remove_drive]]                   # nach allen Partitionen und Laufwerken, in Dateireihenfolge
id = 1
lun = 0
```

Prüfregeln: [data-model.md](../data-model.md), „Prüfung beim Laden“.

## Ablauf `build` (Ausgabe)

Wie bisher, nach dem Eintragen und den Partitionen zusätzlich je Entfernung:

```text
    Laufwerk ID 1/LUN 0 entfernt [1/1] (9.8 s)
  1 Laufwerk entfernt
```

- Zeigt „add drive“ bei der Rückfrage ein anderes Laufwerk („REMOVE DEV. … LUN. …“), antwortet das Werkzeug mit `N` und bricht den Bau ab („add drive will ID 0/LUN 1 entfernen statt ID 1/LUN 0; nichts entfernt“).
- Weicht die Tabelle danach von der Erwartung ab, wird nichts abgelegt („Laufwerkstabelle nach dem Entfernen von ID 1/LUN 0: … statt …“).
- Hänger oder nicht gesetzter Konfigurationsmodus: Neustart wie beim Eintragen, Bildschirmfotos unter `diag/…/haenger-remove-drive-<n>/`.

## Ablage `test_data/real/`

`luns_entfernt.dhd.xz`, `luns_entfernt.s01.xz`, `luns_entfernt.s10.xz`, `luns_entfernt.expected.json` und ein Eintrag in `manifest.json` (Format wie Spec 024, mit `lun_files` für `.s01` und `.s10`). Bisherige Dateien bleiben byte-gleich.

## Sollwerte `luns_entfernt.expected.json` (Auszug)

```json
{
  "c64": {
    "drive_status": "73, CMD HD DOS V1.92, 00, 00",
    "drives": [[0, 0], [0, 1]],
    "partitions": ["SYSTEM", "GRENZE", "D81", "ZWEITE", "D41 … wie luns_grenze"]
  },
  "scenario_values": {
    "drives": [{"id": 1, "lun": 0, "in_table": true, "size_bytes": 3145728},
               {"id": 0, "lun": 1, "in_table": true, "size_bytes": 2097152}],
    "removed_drives": [{"id": 1, "lun": 0}]
  }
}
```
