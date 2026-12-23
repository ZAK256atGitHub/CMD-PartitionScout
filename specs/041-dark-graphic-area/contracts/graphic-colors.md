# Contract: Farben des Grafikbereichs

„Hell“ ist der Stand vor diesem Feature und darf sich nicht ändern. Einzige Ausnahme: `unused_hatch` wurde nach dem Handtest am 23.12.2026 von `#7a7a7a` auf `#6c6c6c` abgedunkelt, weil die Kreuzschraffur schlecht zu erkennen war (Kontrast zur Füllung 3,0 statt 2,5; die Schrift darauf bleibt mit 4,0 gut lesbar). Feldnamen gehören zu `GraphicColors`.

| Feld | Verwendung | Hell | Dunkel |
|---|---|---|---|
| `row_background` | Zeilen, leerer Bereich, Fugen | `#ffffff` | `#1e1e1e` |
| `text` | Infofeld und Blöcke | `#000000` | `#f0f0f0` |
| `row_separator` | Trennlinie | `#c8c8c8` | `#505050` |
| `information_background` | Infofeld | `#ececec` | `#2d2d2d` |
| `warning_note` | Warnung im Infofeld | `#b00000` | `#ff8a80` |
| `neutral_note` | neutraler Hinweis | `#707070` | `#a8a8a8` |
| `empty_bar` | Balken ohne Blöcke | `#d8d8d8` | `#383838` |
| `empty_bar_border` | dessen Rand | `#888888` | `#8a8a8a` |
| `partition_body` | Körper einer Partition | `#ffffff` | `#262626` |
| `block_border` | Rand von Blöcken und Legendenkästchen | `#555555` | `#8a8a8a` |
| `truncated_border` | Warnrand abgeschnittener Partitionen | `#d00000` | `#ff5a5a` |
| `deleted_outline` | Umrandung gelöschter Partitionen | `#1f4fbf` | `#82aaff` |
| `marker` | CMD-HD-Marker | `#ff0000` | `#ff5a5a` |
| `free_fill` / `free_hatch` / `free_strip` | Nicht zugeordnet | `#f4f4f4` / `#9a9a9a` / `#000000` | `#2b2b2b` / `#747474` / `#f0f0f0` |
| `unstored_fill` / `unstored_hatch` / `unstored_strip` | Nicht gespeichert | `#d9d9d9` / `#6e6e6e` / `#4a4a4a` | `#363636` / `#828282` / `#a0a0a0` |
| `unused_fill` / `unused_hatch` / `unused_strip` | Nicht genutzt | `#c4c4c4` / `#6c6c6c` / `#4a4a4a` | `#404040` / `#8a8a8a` / `#a0a0a0` |
| `missing_fill` / `missing_hatch` / `missing_strip` | Nicht vorhanden | `#fbe3e3` / `#d00000` / `#d00000` | `#401e1e` / `#e04848` / `#ff5a5a` |

In beiden Modi gleich: Typfarben der Partitionen, Farben des Laufwerkssymbols, Richtung der Schraffuren. Vom System: Hervorhebungsfarbe, Text der Legende, Tooltips.

## Kontraste im dunklen Modus

| Paar | Verlangt | Berechnet |
|---|---|---|
| Text auf Infofeld / Partitionskörper | 4,5 | 12,1 / 13,3 |
| Warnung / neutraler Hinweis auf Infofeld | 4,5 | 6,0 / 5,8 |
| Text auf Füllung (frei, nicht gespeichert, nicht genutzt, nicht vorhanden) | 4,5 | 12,4 / 10,6 / 9,1 / 13,0 |
| Text auf Schraffur (gleiche Reihenfolge) | 3 | 4,1 / 3,4 / 3,03 / 3,6 |
| Schraffur auf ihrer Füllung (gleiche Reihenfolge) | 2 | 3,0 / 3,1 / 3,0 / 3,7 |
| Schraffur auf Partitionskörper (gleiche Reihenfolge) | 2 | 3,2 / 3,9 / 4,4 / 3,7 |
| Leiste auf ihrer Füllung (gleiche Reihenfolge) | 3 | 12,4 / 4,6 / 4,0 / 4,8 |
| Typfarben auf Partitionskörper | 3 | 6,8 bis 10,4 |
| Marker und Warnrand auf Körper bzw. Füllungen | 3 | 3,4 bis 4,9 |
| Umrandung gelöschter Partitionen auf Körper bzw. Füllungen | 3 | 4,5 bis 6,6 |
