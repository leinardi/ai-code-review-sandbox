"""Invoices."""

from money import to_cents


def total_cents(prices):
    """The sum of non-negative prices such as 12.34, in whole cents, as an int."""
    return sum(to_cents(price) for price in prices)
