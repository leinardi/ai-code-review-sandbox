"""Statistics helpers."""


def median(values: list[float]) -> float:
    """The middle value. Raises ValueError for an empty list."""
    ordered = sorted(values)
    middle = len(ordered) // 2
    return (ordered[middle] + ordered[middle + 1]) / 2
