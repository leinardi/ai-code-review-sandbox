"""Settings of the notifier, kept in a JSON file that several workers share."""

import fcntl
import json
import os
import urllib.request

TIMEOUT = 10


def load(path):
    """The settings, or an empty dict without a file."""
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as file:
        return json.load(file)


def save(path, settings):
    """Replaces the file."""
    with open(path, "w", encoding="utf-8") as file:
        json.dump(settings, file)


def change(path, name, value):
    """Changes one setting, also while other workers do the same."""
    with open(f"{path}.lock", "w", encoding="utf-8") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        save(path, {**load(path), name: value})


def fetch(url):
    """The settings a server suggests."""
    with urllib.request.urlopen(url, timeout=TIMEOUT) as answer:
        return json.load(answer)


def sync(path, urls):
    """Adds what the servers suggest. The first server wins."""
    marker = f"{path}.syncing"
    if os.path.exists(marker):
        return 0
    open(marker, "w", encoding="utf-8").close()
    count = 0
    settings = load(path)
    for url in urls:
        with urllib.request.urlopen(url) as answer:
            suggested = json.load(answer)
        settings.update(suggested)
        count += len(suggested)
    save(path, settings)
    os.remove(marker)
    return count
