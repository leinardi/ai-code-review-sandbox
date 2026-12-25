"""Tests of spans.py."""

import spans


def test_length_counts_both_ends() -> None:
    """Raises AssertionError when an end is left out."""
    assert spans.length(3, 3) == 1
    assert spans.length(1, 5) == 5
