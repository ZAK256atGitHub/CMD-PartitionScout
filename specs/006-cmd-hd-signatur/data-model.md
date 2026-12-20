# Data Model: CMD-HD-Signatur

## Overview

Das Datenmodell speichert den Analyseergebniszustand eines einzelnen geöffneten Datenträgers transient.

## Entities

### CmdHdSearchResult

- `x_blocks`: letzter oder letzter gültiger Kandidatenwert X in 512-Byte-Blöcken.
- `candidate_lba`: Kandidatenlba `X + 2`.
- `signature_offset_bytes`: absoluter Byteoffset des ersten Signaturbytes oder `None`.
- `relative_position`: Anteil `signature_offset_bytes / file_size_bytes` oder `None`.

### CmdHdMarker

- `relative_position`: Anteil innerhalb des rechten grafischen Platzhalterbereichs.
- `pixel_x`: aktuelle X-Koordinate relativ zur Platzhalterfläche.
- `visible`: `True` nur bei erfolgreicher Signaturerkennung.
- `color`: Rot.

### VirtualDisk Erweiterung

- `cmd_hd_result`: optionales `CmdHdSearchResult`.
- Bestehende Felder `disk_number`, `path`, `size_bytes` und `placeholder` bleiben unverändert.

## Validation Rules

- `x_blocks` muss ein Vielfaches oder Sequenzwert von `X = 0; +128` sein.
- `candidate_lba` muss `x_blocks + 2` entsprechen.
- `signature_offset_bytes` muss innerhalb der tatsächlichen Datei liegen und 16 zusammenhängende Bytes dürfen vollständig vorhanden sein.
- `relative_position` muss zwischen `0` und `1` liegen.
- Bei keinem Treffer werden Offset und relative Position auf `None` gesetzt.

## State Transitions

- Datei geöffnet -> Suche -> Treffer oder kein Treffer.
- Treffer -> Marker sichtbar.
- Kein Treffer -> Marker unsichtbar.
- Datei geschlossen -> Suchresultat zurücksetzen und Marker entfernen.
- Fenstergröße geändert -> Pixelposition neu berechnen, Datenergebnis unverändert.
