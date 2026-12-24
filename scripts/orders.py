"""Orders."""


def find(orders, legacy_id):
    """The order with this legacy_id, or None."""
    return next((order for order in orders if str(order["legacy_id"]) == str(legacy_id)), None)


def total(orders):
    """The sum of all orders, in euros."""
    return sum(float(order["price"]) for order in orders)
