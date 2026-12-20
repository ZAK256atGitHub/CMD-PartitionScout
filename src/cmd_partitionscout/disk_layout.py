from __future__ import annotations


def calculate_marker_pixel(relative_position: float | None, graphic_width: int) -> int | None:
    graphic_width = max(0, graphic_width)
    if relative_position is None:
        return None
    position = max(0.0, min(1.0, relative_position))
    return min(graphic_width, round(graphic_width * position))


def format_size(size_bytes: int) -> str:
    size_bytes = max(0, size_bytes)
    if size_bytes < 1024:
        return f"{size_bytes} Byte"

    units = ("KB", "MB", "GB", "TB")
    value = float(size_bytes)
    unit = units[0]
    for unit in units:
        value /= 1024
        # The unit of the last pass is used after the loop.
        if value < 1024 or unit == units[-1]:
            break

    if value.is_integer():
        return f"{int(value)} {unit}"
    return f"{value:.1f} {unit}"


def calculate_relative_width(size_bytes: int, maximum_size_bytes: int) -> float:
    size_bytes = max(0, size_bytes)
    maximum_size_bytes = max(0, maximum_size_bytes)
    if maximum_size_bytes == 0:
        return 0.0
    return min(1.0, size_bytes / maximum_size_bytes)


def calculate_pixel_width(
    available_width: int,
    size_bytes: int,
    maximum_size_bytes: int,
    minimum_width: int = 20,
) -> int:
    available_width = max(0, available_width)
    size_bytes = max(0, size_bytes)
    if size_bytes == 0 or available_width == 0:
        return 0

    relative_width = calculate_relative_width(size_bytes, maximum_size_bytes)
    if relative_width <= 0:
        return 0

    proportional_width = round(available_width * relative_width)
    proportional_width = min(available_width, max(0, proportional_width))
    if proportional_width == 0:
        return 0

    effective_minimum = min(minimum_width, available_width)
    return min(available_width, max(effective_minimum, proportional_width))
