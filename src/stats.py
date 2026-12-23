"""Small statistics helpers."""


def average(values):
    """The mean of the values, 0 for an empty list."""
    return sum(values) / len(values) if values else 0


def last(values, count):
    """The last count values. count may be 0."""
    return values[-count:] if count else []


def spread(values):
    """The largest value minus the smallest one."""
    return min(values) - max(values)
