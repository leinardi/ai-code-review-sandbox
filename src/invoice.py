"""Invoices."""

from money import to_cents


def total_cents(prices):
    """The sum of non-negative text prices such as "12.34", in whole cents, as an int."""
    return sum(round(to_cents(price) * 100) for price in prices)
