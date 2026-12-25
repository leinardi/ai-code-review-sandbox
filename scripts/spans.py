"""Helpers for spans of integers."""


def length(first: int, last: int) -> int:
    """The number of integers from first to last, both included."""
    return last - first + 1


def overlaps(a: tuple[int, int], b: tuple[int, int]) -> bool:
    """Whether two spans, both ends included, share at least one integer."""
    return a[0] <= b[1] or b[0] <= a[1]
