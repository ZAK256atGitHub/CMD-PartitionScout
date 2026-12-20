# Contract: `cmd_partitionscout.dev_block` (Qt-frei)

```python
CONFIG_BLOCK_OFFSET = 0x400
CONFIG_BLOCK_SIZE = 0x200
SLOT_COUNT = 0x38   # 56

def read_config_block(path: str | Path, cmd_hd_start_bytes: int) -> bytes | None
def parse_dev_block(raw: bytes) -> DevBlock
def build_drive_rows(dev_block: DevBlock, layouts: Sequence[DiskLayout]) -> tuple[DriveRow, ...]
```

## read_config_block

- Liest `[cmd_hd_start_bytes + $400, + $600)`.
- `None` bei negativem Start, wenn der Bereich nicht vollständig in der Datei liegt, sowie bei `OSError`/`ValueError`. Wirft keine Ausnahme.

## parse_dev_block

- Vorbedingung: `len(raw) == 512`, sonst `ValueError`.
- `os_entries`: genau 4. Felder je Eintrag (Basis b = $0400 + n*$40):

| Feld | Offset | Länge | Wert |
|---|---|---|---|
| Zielseite | b+$00 | 1 | `$94` |
| Seitenzahl | b+$01 | 1 | dezimal „108 Seiten (27 KB)“ |
| Lage | b+$02 | 2 | MSB, „Sektor $000E (Byte $0E00)“ |
| Prüfsumme | b+$04 | 2 | `$2605` |
| unbekannt | b+$06 | 10 | „unbekannt“ (`state` `unknown`) |
| Version | b+$10 | 8 | ASCII, führende Leerzeichen entfernt |
| Datum | b+$18 | 8 | ASCII |
| unbekannt | b+$20 | 32 | „unbekannt“ |

  Titel: n=0 „OS 0 – HD-DOS“, n=1 „OS 1 – GEOS-OS“, sonst „OS n“; `empty` ⇔ alle 64 Byte $00 (Titelzusatz „leer“). Nicht druckbare ASCII-Zeichen werden als „.“ dargestellt.
- `fields` (Geräteparameter, Signatur):

| Feld | Offset | Länge | Wert / state |
|---|---|---|---|
| unbekannt | $05E0 | 1 | unknown |
| Geräteadresse | $05E1 | 1 | dezimal |
| Standardpartition | $05E2 | 1 | dezimal |
| Partitionsnummer (vermutlich) | $05E3 | 1 | dezimal |
| Geräteadresse / Swap (vermutlich) | $05E4 | 1 | $88 → „Swap 8“, $89 → „Swap 9“, sonst dezimal |
| Host-ID-Maske | $05E5 | 1 | gesetzte Bits als „ID n“ (z. B. „ID 7“), 0 → „keine“ |
| Lage Partitionstabelle | $05E6 | 2 | MSB, „Sektor $0100 (Byte $10000)“ |
| reserviert | $05E8 | 8 | `reserved_ok` bei lauter $00, sonst `reserved_nonzero` |
| Erkennungstext | $05F0 | 8 | ASCII („CMD HD  “) |
| Erkennungscode | $05F8 | 8 | Hex |
| Signatur | $05F0 | 16 | „gültig“ / „ungültig“ (`error`) |

- Abdeckung: Die Bytes aller OS- und Parameterfelder (ohne die zusammenfassende Zeile „Signatur“) sowie die `byte_offsets` aller Slots bilden zusammen genau die Menge $0400–$05FF, ohne Überschneidung (SC-003).
- `slots`: genau 56, Statusregeln laut [data-model.md](../data-model.md).
- `table_end_block`: Start des Endmarken-Slots oder `None`.

## build_drive_rows

- Ergebnis: 56 Slot-Zeilen in Slot-Reihenfolge, gefolgt von den Zusatzzeilen für jedes `layout` mit `in_drive_map == False` (in Index-Reihenfolge).
- `disk_index` ist der Index des passenden Layouts. Die Zuordnung erfolgt über (ID, LUN) nur für Slots mit `is_device` und nicht `duplicate`.
- Severity: `behind_end` → `muted`; `no_end_marker`, `invalid_id_lun`, `duplicate`, `end_before_start`, „Datei fehlt“ → `error`; sonst `normal`.
- Der Tooltip enthält die Erklärung des Status und, falls vorhanden, die `detail`-Texte der `DiskNote`s des Layouts, getrennt durch Zeilenumbruch. Kein Text nennt die 55-Geräte-Grenze.
