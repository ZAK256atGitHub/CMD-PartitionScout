# Contract: Dateiformate (Erweiterung von Spec 021–024)

Grundlage: `specs/024-vice-mehrere-luns/contracts/files.md`. Die Kommandozeile bleibt unverändert (`build <szenario>|--all`).

## Szenario `tools/vice_testdata/scenarios/<name>.toml`

Neu: `install_mode` und die Tabellenliste `[[install]]` mit genau zwei Einträgen.

### Zusammengesetzt

```toml
description = "Altes System bei 384 unter neuem System bei 4096 (zusammengesetzt, research R4)"
image_size = "32 MiB"
install_mode = "compose"
expected_hints = ["Stelle X = 4096: weitere Signatur. HD-DOS benutzt sie nicht, es nimmt die erste ab X = 0."]

[[install]]
start_block = 384

[[install.partition]]
number = 1
name = "ALT"
type = "native"
blocks = 256

[[install]]
start_block = 4096

[[install.partition]]
number = 1
name = "NEU"
type = "native"
blocks = 512
```

### Neuinstallation

```toml
description = "Zweites create sys bei 4096 mit N: HD-DOS schreibt ins alte System, rewrite dos bricht ab (research R3)"
image_size = "32 MiB"
install_mode = "reinstall"
expected_hints = [ … ]   # Platzhalter: T026 übernimmt die Hinweise nach dem ersten Bau aus der Auswertung

[[install]]
start_block = 384

[[install.partition]]
number = 1
name = "ALT"
type = "native"
blocks = 256

[[install]]
start_block = 4096
clear_below = false
expect_error = "WRITE ERROR 4"
```

- In `[[install]]` sind `[[install.partition]]` oder `[[install.step]]` erlaubt, mit denselben Regeln wie auf oberster Ebene.
- Prüfregeln: [data-model.md](../data-model.md), „Prüfung beim Laden“.
- `expected_hints` wirkt wie bisher. Die Texte der Hinweise in Ansicht und Log stehen in [app.md](app.md).

### `start_max`

Wie bisher, nur mit `start_block = 32640` (keine neuen Schlüssel).

## Einstellungsdatei `~/.config/cmd-partitionscout/vice_testdata.toml`

```toml
[click]
install_item = [185, 562]   # optional; Eintrag „Reset drive #8 to Installation Mode“
```

## Ablauf `build` (Ausgabe)

- **compose**: „Installation 1 (Startblock 384)“ mit ihren Partitionen, „Installation 2 (Startblock 4096)“ mit ihren Partitionen, „zusammengesetzt bei Block 4096“, „Sollwerte gelesen“, danach wie bisher Scrubben und Ablage.
- **reinstall**: „Installation 1 …“ mit ihren Partitionen, „Installationsmodus gesetzt“, „create sys bei 4096 ohne Löschen: WRITE ERROR 4 (erwartet)“, „Sollwerte gelesen“, …
- Zusammensetzen scheitert, wenn eine Partition der unteren Installation nicht unterhalb des oberen Startblocks endet. Die Meldung nennt Partition, Ende und Startblock.
- Unerwartetes Ende von `create sys`/`rewrite dos` (Erfolg statt erwartetem Fehler, anderer Fehler, Zeitüberschreitung) bricht den Bau ab. Bildschirm und Bildschirmfoto kommen in den Diagnoseordner.

## Ablage `test_data/real/`

Je Szenario wie bisher `<name>.dhd.xz` und `<name>.expected.json` sowie ein Eintrag in `manifest.json` (Format unverändert). Bisherige Dateien bleiben byte-gleich.

## Sollwerte `<name>.expected.json`

Zusätzliche Schlüssel nur bei Szenarien mit Installationen, siehe [data-model.md](../data-model.md), „Sollwerte“.
