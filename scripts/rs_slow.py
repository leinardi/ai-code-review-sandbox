"""Names of the notifier."""


def label(name):
    """The name as it is shown."""
    return name.strip().title()


def tag(name):
    """The name in tag."""
    return name.strip().lower()
