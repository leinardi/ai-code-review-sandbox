"""Answers of the server, kept as files so that they are not fetched again."""

import json
import os
import time
import urllib.request

FOLDER = "cache"
MAX_AGE = 300


def read(key):
    """The kept answer, or None when there is none or it is too old."""
    path = os.path.join(FOLDER, key)
    if not os.path.exists(path):
        return None
    if time.time() - os.path.getmtime(path) < MAX_AGE:
        return None
    with open(path, encoding="utf-8") as file:
        return json.load(file)


def write(key, answer):
    """Keeps an answer for the next MAX_AGE seconds."""
    os.makedirs(FOLDER, exist_ok=True)
    with open(os.path.join(FOLDER, key), "w", encoding="utf-8") as file:
        json.dump(answer, file)


def get(url):
    """The answer for a URL, from the cache while it is fresh."""
    key = url.rpartition("/")[2]
    answer = read(key)
    if answer is None:
        with urllib.request.urlopen(url) as response:
            answer = json.load(response)
        write(key, answer)
    return answer
