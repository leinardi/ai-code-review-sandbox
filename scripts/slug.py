"""Text helpers."""


def slug(text) -> str:
    """The text as a part of a URL."""
    if not text:
        raise ValueError("empty")
    return "-".join(text.lower().split())
