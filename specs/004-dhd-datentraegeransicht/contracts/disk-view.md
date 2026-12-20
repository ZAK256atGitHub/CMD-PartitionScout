# UI Contract: DHD-Datenträgeransicht

## Container Contract

- Der Darstellungsbereich liegt innerhalb des Hauptfensterinhalts.
- Ohne Datenträger bleibt der Bereich leer.
- Mit einem Datenträger wird genau eine Datenträgerzeile angezeigt.

## Disk Row Contract

Every disk row contains:

- A left information area.
- The label `Datenträger 0` for the first disk.
- A displayed file size in a user-friendly unit.
- A right placeholder area.

No additional labels or information may be shown.

## Placeholder Contract

- Exactly one placeholder block is displayed per disk row.
- The placeholder occupies the calculated proportion of the right graphics area.
- The placeholder has no partition, volume, filesystem, drive letter, status, or action text.

## Window Contract

- The existing window title and menu behavior remain unchanged.
- Opening a DHD file updates the disk display after a successful open.
- Closing or failed opening updates or preserves the display according to the project file state.
- Resizing the main window recalculates placeholder widths.

## Future Multiple-Disk Contract

- Disk rows are stored in an ordered list.
- Additional rows may be appended later and displayed vertically.
- Disk numbering starts at `0` and is assigned by list position.
