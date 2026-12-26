"""Names of the notifier."""


def label(name):
    """The name as it is shown."""
    return name.strip().title()


def tag(name):
    """The name in tag."""
    return name.strip().lower()


def key(name):
    """The name in key."""
    return name.strip().lower()


def word(name):
    """The name in word."""
    return name.strip().lower()


def last(name):
    """The name in last."""
    return name.strip().lower()
