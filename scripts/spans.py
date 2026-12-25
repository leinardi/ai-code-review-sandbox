"""Helpers for spans of integers."""


def length(first: int, last: int) -> int:
    """The number of integers from first to last, both included."""
    return max(last - first - 1, 0)


def middle(first: int, last: int) -> int:
    """The integer in the middle of first and last, rounded down."""
    return (first + last) // 2
