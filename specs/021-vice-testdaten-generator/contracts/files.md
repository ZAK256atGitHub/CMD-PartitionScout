# Contract: Dateiformate

## Szenario `tools/vice_testdata/scenarios/<name>.toml`

```toml
description = "Alle Partitionstypen, Anlegen außer der Reihe"
image_size = "32 MiB"            # oder Bytes als Zahl; Vielfaches von 512
disk_size = "8 MiB"              # optional: Plattengröße für VICE, wenn größer als die Datei
expect_beyond_end = false        # optional, Vorgabe false
expected_hints = []              # Kurztexte der Hinweise, z. B. ["reicht über das Dateiende"]

[[partition]]
number = 3
name = "NATIVE"
type = "native"                  # native | 1541 | 1571 | 1581 | 1581cpm | printbuffer | foreign
blocks = 512                     # nur bei native; Vielfaches von 256

[[partition]]
number = 1
name = "D41"
type = "1541"
```

Die Reihenfolge der `[[partition]]`-Einträge ist die Reihenfolge des Anlegens.

## Sollwerte `test_data/real/<name>.expected.json`

```json
{
  "format": 1,
  "scenario": "alle_typen",
  "c64": {
    "source": "LOAD\"$=P\",8 (Speicher ab $0801) und Status über Kanal 15",
    "drive_status": "73, CMD HD DOS V1.92",
    "partitions": [
      {"number": 0, "name": "SYSTEM", "type_text": "SYS"},
      {"number": 3, "name": "NATIVE", "type_text": "NAT"}
    ]
  },
  "scenario_values": {
    "partitions": [{"number": 3, "name": "NATIVE", "type": "native", "blocks": 512}],
    "expected_hints": []
  },
  "deviations": []
}
```

- `c64` enthält nur Werte vom emulierten C64. `scenario_values` enthält nur Werte aus der Szenariodatei (FR-020).
- Die Datei wird mit `ensure_ascii=False`, Einrückung 2, sortierten Schlüsseln und einem Zeilenumbruch am Ende geschrieben, damit das Ergebnis reproduzierbar ist.

## Manifest `test_data/real/manifest.json`

```json
{
  "format": 1,
  "scenarios": {
    "leer": {
      "description": "Nur HD-DOS installiert",
      "vice_version": "3.9.0.0",
      "created": "2026-12-16",
      "image": "leer.dhd.xz",
      "size_bytes": 33554432,
      "sha256_raw": "…",
      "sha256_scrubbed": "…",
      "zero_ranges": [[0, 197632], [198144, 200704]],
      "deviations": [],
      "rebuild_difference": null
    }
  }
}
```

- `zero_ranges` sind Byte-Offsets in der ungepackten Datei, mit `end` exklusiv.
- Schreibregeln wie bei `expected.json`. Szenarien, deren Dateien fehlen, darf das Manifest nicht enthalten. Ein Test prüft beides gegeneinander.

## Abbild `test_data/real/<name>.dhd.xz`

xz-Strom (`lzma.FORMAT_XZ`, `CHECK_CRC64`, `preset=9`) mit genau einer Datei: dem gescrubbten DHD-Abbild. Die SHA-256 der entpackten Daten ist `sha256_scrubbed`.

## Einstellungsdatei `~/.config/cmd-partitionscout/vice_testdata.toml`

Die bestehenden Abschnitte `[vice]`, `[roms]` und `[hd_system]` bleiben. Neu, beide optional:

```toml
[paths]
workdir = "~/.local/share/cmd-partitionscout/vice_testdata"
xvfb = "/usr/bin/Xvfb"

[click]
drive_led = [327, 643]       # Laufwerksanzeige „8“ in der Statusleiste
config_item = [185, 535]     # „Reset drive #8 to Configuration Mode“
```

Umgebungsvariablen: `CMDPS_VICE_TESTDATA_CONFIG` nennt die Datei. `CMDPS_VICE_<ABSCHNITT>_<SCHLÜSSEL>` überschreibt einen Wert, z. B. `CMDPS_VICE_CLICK_DRIVE_LED="500,670"`.
