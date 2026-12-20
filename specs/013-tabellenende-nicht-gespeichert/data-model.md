# Data Model: Ende der Laufwerkstabelle und „Nicht gespeichert“-Bereiche

Aufbauend auf [012 data-model](../012-cmd-hd-scsi-luns/data-model.md). Alle Werte sind 512-Byte-Blöcke.

## DriveMap (neu, `disk_set.py`)

| Feld | Typ | Bedeutung |
|---|---|---|
| `entries` | `tuple[DriveMapEntry, ...]` | gültige Einträge vor der Endmarke, in Slotreihenfolge (ohne ID > 6, LUN > 7, Doppelte) |
| `end_block` | `int \| None` | Startadresse der Endmarke; `None`, wenn keine Endmarke vorhanden ist oder das Ende unbrauchbar ist (≤ höchster Start, R2) |
| `has_end_marker` | `bool` | `False`, wenn die Slots 0–55 kein `$FF` enthalten |

`read_drive_map` gibt `DriveMap | None` zurück (`None` = Bereich nicht lesbar, wie bisher).
`build_disk_layouts` nimmt `DriveMap`, eine Folge von `DriveMapEntry` (Ende unbekannt, mit Endmarke) oder `None`.

## DiskLayout (erweitert)

| Feld | neu | Bedeutung |
|---|---|---|
| `owned_end_block` | geändert | nächster größerer Start bzw. Tabellenende; `None` nur noch ohne bekanntes Ende beim letzten Datenträger |
| `is_last` | ja | Datenträger mit dem höchsten Start; nimmt Partitionen über sein Bereichsende hinaus auf |
| `gap_tolerated` | ja | Datei ist genau 1 Block kürzer als ihr Bereich, keine Partition im Lückenblock |
| `display_blocks` | geändert | echte angezeigte Länge (Datei, Bereich, beim letzten Datenträger auch hineinreichende Partitionen); bei `gap_tolerated` ohne den Lückenblock |
| `notes` | erweitert | zusätzlich `NO_END_MARKER` („Laufwerkstabelle ohne Endmarke“) auf Datenträger 0 |

Abgeleitet: `area_blocks` = Bereichslänge für die Zonen (bei `gap_tolerated` = Dateilänge).

## DiskSegment (erweitert, `partition_layout.py`)

| Feld | neu | Bedeutung |
|---|---|---|
| `kind` | erweitert | zusätzlich `UNSTORED_KIND = "unstored"` |
| `unstored_from_blocks` | ja | lokaler Beginn des grau überlagerten Teils eines Partitionsteils |
| `missing_from_blocks` | geändert | lokaler Beginn des rot überlagerten Teils (jetzt nur noch „Nicht vorhanden“) |
| `display_blocks` | ja | Anzeigegewicht (`float`) für die Breite; `None` = `size_blocks` |

Eigenschaften: `is_unstored`, `compressed` (`display_blocks is not None`), `weight` (Anzeigegewicht), `unstored_blocks` (grau überlagerter Teil), `missing_blocks` (rot überlagerter Teil).

## Zonen eines Datenträgers (lokal)

```
0 ── Datei ──┬── Bereich ──────────────┬── angezeigte Länge
  frei/Part. │ Nicht gespeichert (grau)│ Nicht vorhanden (rot)
             └ (fehlt die Datei: alles ab 0 rot)
Datei > Bereich:  [Bereich, Datei) = Überlappt
```

## Verkürzung (je Zeile)

N = Σ `unstored`-Blöcke, R = Σ übrige Blöcke. Wenn R > 0 und N > R/3: Gewicht jedes `unstored`-Abschnitts = Blöcke · (R/3)/N. Zeilenlänge = round(Σ Gewichte).
