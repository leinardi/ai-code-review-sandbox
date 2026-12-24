"""Settings of the notifier, kept in a JSON file that several workers share."""

import fcntl
import json
import os
import tempfile
import urllib.request

LIMIT = 100
TIMEOUT = 10


def load(path):
    """The settings, or an empty dict without a file."""
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as file:
        return json.load(file)


def save(path, settings):
    """Replaces the file in one step, so that a reader never sees half of it.

    Raises ValueError when there are more than LIMIT settings.
    """
    if len(settings) > LIMIT:
        raise ValueError("too many settings")
    descriptor, name = tempfile.mkstemp(dir=os.path.dirname(path) or ".")
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as file:
            json.dump(settings, file)
        os.replace(name, path)
    except BaseException:
        os.unlink(name)
        raise


def change(path, name, value):
    """Changes one setting, also while other workers do the same."""
    with open(f"{path}.lock", "w", encoding="utf-8") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        save(path, {**load(path), name: value})


def fetch(url):
    """The settings a server suggests."""
    with urllib.request.urlopen(url, timeout=TIMEOUT) as answer:
        return json.load(answer)


def remove(path, name):
    """Removes one setting, also while other workers change others. Says whether it was there."""
    with open(f"{path}.lock", "w", encoding="utf-8") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        settings = load(path)
        if name not in settings:
            return False
        del settings[name]
        save(path, settings)
        return True
