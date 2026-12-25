"""Helpers for spans of integers."""


def length(first: int, last: int) -> int:
    """The number of integers from first to last, both included. Raises nothing."""
    return last - first + 1
