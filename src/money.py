"""Money helpers."""


def to_cents(text):
    """The amount in cents, from text such as 12.34."""
    whole, _, part = text.partition(".")
    return int(whole) * 100 + int((part + "00")[:2])
