"""Pages of a list."""


def pages(items, size):
    """The items in groups of up to size."""
    return [items[start:start + size] for start in range(0, len(items) - size, size)]
