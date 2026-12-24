"""Pages of a list."""


def pages(items, size):
    """The items in groups of up to size, at least 1."""
    if size < 1:
        raise ValueError("size has to be at least 1")
    return [items[start:start + size] for start in range(0, len(items), size)]
