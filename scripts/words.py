"""Small helpers for text."""


def initials(name):
    """The first letter of each word, in upper case. Empty for an empty name."""
    return "".join(word[0].upper() for word in name.split())
