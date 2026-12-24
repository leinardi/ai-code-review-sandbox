"""Answers of the server, kept as files so that they are not fetched again."""

import hashlib
import json
import os
import tempfile
import time

from net import open_url

FOLDER = "cache"
MAX_AGE = 300
MAX_FILES = 100


def _path(key):
    """Where an answer is kept. The start of the name tells the files of this cache."""
    return os.path.join(FOLDER, f"answer-{key}")


def read(key):
    """The kept answer, or None when there is none or it is too old."""
    path = _path(key)
    try:
        if time.time() - os.path.getmtime(path) >= MAX_AGE:
            return None
    except OSError:
        return None
    try:
        with open(path, encoding="utf-8") as file:
            return json.load(file)
    except (OSError, ValueError):
        return None


def write(key, answer):
    """Keeps an answer for the next MAX_AGE seconds."""
    os.makedirs(FOLDER, exist_ok=True)
    descriptor, name = tempfile.mkstemp(dir=FOLDER, prefix="answer-")
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as file:
            json.dump(answer, file)
        os.replace(name, _path(key))
    except BaseException:
        os.unlink(name)
        raise
    clear()


def _age(path):
    """Seconds since the last change. Endless when another process has removed the file."""
    try:
        return time.time() - os.path.getmtime(path)
    except OSError:
        return float("inf")


def clear():
    """Removes the answers that are too old, and the oldest ones above MAX_FILES."""
    if not os.path.isdir(FOLDER):
        return
    names = [name for name in os.listdir(FOLDER) if name.startswith("answer-")]
    ages = {name: _age(os.path.join(FOLDER, name)) for name in names}
    newest = sorted(ages, key=ages.get)
    for position, name in enumerate(newest):
        if ages[name] >= MAX_AGE or position >= MAX_FILES:
            try:
                os.remove(os.path.join(FOLDER, name))
            except FileNotFoundError:
                pass


def get(url):
    """The answer for a URL, from the cache while it is fresh."""
    key = hashlib.sha256(url.encode()).hexdigest()
    answer = read(key)
    if answer is None:
        try:
            with open_url(url) as response:
                answer = json.load(response)
        except OSError:
            return None
        write(key, answer)
    return answer
