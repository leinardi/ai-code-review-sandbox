"""Titles."""


def shorten(text, limit):
    """The text with at most limit characters, limit being at least 1. A cut ends in an ellipsis."""
    return text if len(text) <= limit else text[: limit - 1] + "…"
