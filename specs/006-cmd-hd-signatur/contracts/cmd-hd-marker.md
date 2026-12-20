# UI Contract: Rote CMD-HD-Markierung

## Marker Contract

- The marker is a red vertical line.
- It is rendered only after exact signature detection.
- It is positioned in the right graphical placeholder area.
- It must not alter the disk placeholder width or the main window size.

## Position Contract

```text
relative_position = cmd_hd_offset / file_size_bytes
pixel_x = round(graphical_width * relative_position)
pixel_x = clamp(pixel_x, 0, graphical_width)
```

Examples:

- offset at 25% -> 25% of graphic width.
- offset at 50% -> 50% of graphic width.

## Resize Contract

- Window resize recalculates `pixel_x` from the unchanged relative position.
- Opening or closing the file must not resize the window.
- The line remains within the right placeholder area.

## No-Treffer Contract

- No red line is added for missing, damaged, too-small, or end-of-file cases.
- The existing disk row and placeholder remain visible.
