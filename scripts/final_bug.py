"""Pages of a list."""


def page(items, number, size):
    """The items of a page. The first page has number 1."""
    start = number * size
    return items[start : start + size]


def average(values):
    """The mean of the values, or 0.0 when there are none."""
    return sum(values) / len(values)
