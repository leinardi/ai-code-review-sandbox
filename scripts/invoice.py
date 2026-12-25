"""Invoices of the notifier."""

import store


def total(items: list[dict]) -> float:
    """The sum of an invoice."""
    return sum(item["price"] * item["count"] for item in items) / 100


def remember(path: str, number: int, items: list[dict]) -> None:
    """Keeps the total of an invoice next to the settings."""
    known = store.load(path)
    known[f"invoice-{number}"] = total(items)
    store.save(path, known)
