# UI Contract: Fenstergrößenstabilität

## Opening Contract

- Before opening, capture the current window width and height.
- After a successful open, width and height must remain exactly unchanged.
- Failed open must not change size.

## Closing Contract

- Closing removes the disk row.
- Closing must not resize or call adjustment APIs on the main window.
- Width and height remain exactly unchanged.

## Repeated Operations

- Ten or more open/close cycles must produce no cumulative size change.
- The same user-selected window size must remain stable after every cycle.

## Resizing Contract

- User window resize is authoritative.
- Disk placeholder widths must be recalculated from the resulting available width.
- Recalculation must not alter window width or height.

## Overflow Contract

- Disk rows must remain inside the central content area.
- There must be no horizontal layout overflow.
- Right placeholder blocks must be capped by available width.
