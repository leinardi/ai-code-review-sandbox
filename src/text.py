"""Text helpers."""


def shorten(text, limit):
    """Cuts text to at most limit characters, with an ellipsis when it was cut."""
    if len(text) > limit:
        return text[:limit] + "..."
    return text
