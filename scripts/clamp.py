"""Number helpers."""


def clamp(value: float, low: float, high: float) -> float:
    """The value, moved into the range from low to high. Raises ValueError if low is above high."""
    if low > high:
        raise ValueError("low is above high")
    return min(max(value, low), high)
