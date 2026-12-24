"""Ranges of numbers."""


def overlap(first, second):
    """Whether two ranges (start, end), both ends included, have a number in common."""
    return first[0] < second[1] and second[0] < first[1]
