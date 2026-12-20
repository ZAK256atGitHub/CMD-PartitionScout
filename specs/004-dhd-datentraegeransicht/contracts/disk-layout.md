# Layout Contract: Proportionale Datenträgerbreite

## Input

- `available_graphic_width`: positive Pixelbreite des rechten Darstellungsbereichs.
- `disk_sizes`: Liste der Dateigrößen in Bytes.

## Calculation

For each disk:

```text
if maximum_size_bytes <= 0:
    relative_width = 0
else:
    relative_width = disk_size_bytes / maximum_size_bytes

pixel_width = round(available_graphic_width * relative_width)
```

## Constraints

- Largest disk: relative width `1.0`.
- Smaller disk: relative width greater than or equal to `0` and less than `1.0`.
- Zero size: pixel width `0`.
- Negative size: not permitted.
- Available width: minimum `0`; no negative returned width.

## Resizing

- Recalculate all pixel widths when `available_graphic_width` changes.
- Relative widths remain unchanged when the window resizes.
- Adding or removing a disk recalculates `maximum_size_bytes` and every relative width.

## Formatting

The actual byte value is formatted for display using one of:

- Bytes
- KB
- MB
- GB
- TB

The formatting must be based on the same `size_bytes` value used for layout.
