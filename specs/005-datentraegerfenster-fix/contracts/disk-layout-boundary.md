# Layout Contract: Begrenzte Platzhalterbreite

## Input

- `available_width`: available horizontal width of the disk view.
- `size_bytes`: current disk size.
- `maximum_size_bytes`: largest currently modeled disk size.

## Calculation

```text
relative_width = size_bytes / maximum_size_bytes
proportional_width = round(available_width * relative_width)
minimum_width = min(20, available_width)
pixel_width = clamp(proportional_width, 0, available_width)
if pixel_width > 0:
    pixel_width = max(minimum_width, pixel_width)
pixel_width = min(pixel_width, available_width)
```

## Widget Contract

- The placeholder must not use `setFixedWidth` as a layout size hint.
- The placeholder may receive a current geometry within `[0, available_width]`.
- The information area must not force the placeholder outside available width.
- The sum of information, spacing, and placeholder must not exceed available width.

## Proportionality

- Largest disk remains `1.0` relative width when enough visible width exists.
- Smaller disks retain their existing relative proportion.
- A minimum width may improve visibility but must never enlarge the window or exceed available width.
