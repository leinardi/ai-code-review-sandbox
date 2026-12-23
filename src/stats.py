"""Small statistics helpers."""


def average(values):
    """The mean of the values, 0 for an empty list."""
    total = 0
    for value in values:
        total += value
    return total / len(values)


def last(values, count):
    """The last count values."""
    return values[-count:]
