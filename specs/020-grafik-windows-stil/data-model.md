# Data Model: Grafikbereich im Stil der Windows-Datenträgerverwaltung

Es gibt keine neuen fachlichen Daten. `DiskSegment`, `VirtualDisk` und `DiskNote` bleiben unverändert. Neu sind nur Darstellungsgrößen.

## Slot (bestehend: `segment_geometries`)

- `(x, width)` je Segment, lückenlos, Summe = Balkenbreite; Mindestbreite `MIN_BLOCK_WIDTH + BLOCK_GAP`.

## Gezeichneter Block (neu: `block_geometries`)

- `(x, width)` je Segment, abgeleitet aus dem Slot.
- Regel: Bei jedem Slot außer dem letzten ist `width = slot_width - BLOCK_GAP`, sofern das Ergebnis ≥ `MIN_BLOCK_WIDTH` ist, sonst `width = slot_width`. `x` bleibt gleich.
- Invarianten: Ein Block liegt immer innerhalb seines Slots, Blöcke überlappen nie, und jeder Block ist ≥ `MIN_BLOCK_WIDTH`, wenn sein Slot es ist.
- Unterteilung: Die Leiste reicht von `y = 0` bis `STRIP_HEIGHT - 1`, der Körper liegt darunter bis zur Unterkante.

## Leistenfarbe (neu: `segment_strip_color`)

| Segment | Leiste | Körper |
|---|---|---|
| Partition | Typfarbe (`PARTITION_TYPE_COLORS`, sonst `UNKNOWN_TYPE_COLOR`) | `#ffffff`, Teilüberlagerungen schraffiert |
| Nicht zugeordnet | `#000000` | `FREE_COLOR` + Schraffur |
| Nicht gespeichert | `#4a4a4a` | `UNSTORED_COLOR` + Schraffur |
| Nicht genutzt | `#4a4a4a` | `UNUSED_COLOR` + Kreuzschraffur |
| Nicht vorhanden | `#d00000` | `MISSING_COLOR` + rote Schraffur |
