# Data Model: DevBlock-Anzeige

Alle Offsets sind relativ zum Beginn der CMD-HD (X*$200) und liegen im Bereich $0400–$05FF; im Rohpuffer `raw` gilt `index = offset - 0x400`.

## DevBlockField (frozen)

| Feld | Typ | Bedeutung |
|---|---|---|
| `group` | str | Gruppenpfad, z. B. `"System-Header/OS 0 – HD-DOS"`, `"Geräteparameter"`, `"Signatur"` |
| `name` | str | Anzeigename, z. B. „Geräteadresse“ |
| `offset` | int | Startoffset ($0400–$05FF) |
| `length` | int | Anzahl Bytes (≥ 1) |
| `raw` | bytes | Rohbytes |
| `value_text` | str | dekodierter Wert („10“, „1.92“, „gültig“, „unbekannt“ …) |
| `state` | str | `normal`, `unknown`, `reserved_ok`, `reserved_nonzero`, `error` |
| `tooltip` | str | Erklärung bzw. Quelle („vermutlich“) |

| `byte_offsets` | tuple[int, ...] | hervorzuhebende Bytes; Standard `range(offset, offset+length)`, bei Zusammenfassungsfeldern explizit |

## OsEntry (frozen)

`index` (0–3), `base` ($0400 + n*$40), `empty` (alle 64 Byte $00), `title` („OS 0 – HD-DOS“, „OS 1 – GEOS-OS“, „OS 2“, „OS 3“), `fields: tuple[DevBlockField, ...]` (Zielseite, Seitenzahl, Lage, Prüfsumme, unbekannt +$06–$0F, Version, Datum, unbekannt +$20–$3F).

## DriveSlot (frozen)

| Feld | Typ | Bedeutung |
|---|---|---|
| `slot` | int | 0–55 |
| `raw_byte` | int | Byte bei $0500+slot |
| `scsi_id` | int | `raw_byte >> 4` |
| `lun` | int | `raw_byte & 0x0F` |
| `start_block` | int | 24 Bit aus $0538/$0570/$05A8 + slot |
| `end_block` | int \| None | Start von Slot+1 bei Slots 0–54 vor der Endmarke (sonst `None`) |
| `status` | str | `ok`, `end_marker`, `behind_end`, `no_end_marker`, `invalid_id_lun`, `duplicate`, `end_before_start` |
| `duplicate_of` | int \| None | erster Slot mit gleicher ID/LUN |

Eigenschaften: `byte_offsets` = ($0500+s, $0538+s, $0570+s, $05A8+s); `blocks` = `end - start` bei `end > start`, sonst `None`; `is_device` = `status in {ok, end_before_start}` (wird von der Anordnung als Gerät gelesen).

Statusregeln (Reihenfolge, FR-012): hinter der ersten Endmarke → `behind_end`; erster $FF → `end_marker`; Slot 55 ohne vorherige Endmarke → `no_end_marker`; ID > 6 oder LUN > 7 → `invalid_id_lun`; ID/LUN bereits in einem früheren Slot mit `is_device` → `duplicate`; `end_block is not None and end_block <= start_block` → `end_before_start`; sonst `ok`.

## DevBlock (frozen)

`raw: bytes` (512), `os_entries: tuple[OsEntry, ...]` (4), `fields: tuple[DevBlockField, ...]` (Geräteparameter + Signatur), `slots: tuple[DriveSlot, ...]` (56), `end_marker_slot: int | None`, `table_end_block: int | None` (Start der Endmarke), `signature_ok: bool`.

Abgeleitet: `device_count` (Slots mit `is_device`), `invalid_count`, `duplicate_count`, `ignored_count` (`behind_end`), `summary_fields()` → Felder der Gruppe „Laufwerkstabelle“: „Laufwerke“ (Anzahl, `byte_offsets` = ID-Bytes aller Geräte-Slots), „Endmarke“ (Slot oder „keine“, `byte_offsets` = vier Bytes des Endmarken-Slots), „Tabellenende“ (Blöcke + Einheit oder „unbekannt“, drei Startbytes der Endmarke), „ungültig / doppelt / ignoriert“ (Anzahlen, ID-Bytes der betroffenen Slots). Die Gruppe „Laufwerkstabelle“ selbst hebt $0500–$05DF hervor.

## DriveRow (frozen)

Eine Zeile der Laufwerksliste.

| Feld | Typ | Bedeutung |
|---|---|---|
| `slot` | DriveSlot \| None | `None` bei Zusatzzeilen |
| `disk_index` | int \| None | Index in `layouts` (= `disk_number` der Grafik) |
| `scsi_id`, `lun` | int \| None | aus Slot bzw. Layout |
| `start_block` | int \| None | Slot-Start bzw. angeordneter Start |
| `file_name` | str | Dateiname oder leer |
| `file_size_bytes` | int \| None | `None` wenn fehlt/kein Datenträger |
| `status_text` | str | „ok“, „Endmarke“, „hinter Endmarke (ignoriert)“, „keine Endmarke“, „ungültige ID/LUN“, „doppelt (Slot k)“, „Ende vor Start“, „Datei fehlt“, „nicht in Laufwerkstabelle“ |
| `severity` | str | `normal`, `muted` (grau), `error` (rot) |
| `tooltip` | str | Erklärung + Hinweise des Datenträgers (`DiskNote.detail`) |

`build_drive_rows(dev_block, layouts) -> tuple[DriveRow, ...]`: 56 Slot-Zeilen. Für gültige Slots (`status == ok` bzw. `end_before_start`) wird das Layout mit gleicher (ID, LUN) und `in_drive_map` gesucht; ist `layout.missing`, gilt `Datei fehlt` (error). Danach folgt je Layout mit `in_drive_map == False` eine Zusatzzeile, sortiert nach Index.
