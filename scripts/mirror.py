"""A local mirror of a release server, which a web server reads while it is updated."""

import hashlib
import json
import os
import shutil

import net


def _digest(path):
    with open(path, "rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def _download(url, target, digest):
    part = f"{target}.part"
    try:
        with net.open_url(url) as source, open(part, "wb") as file:
            shutil.copyfileobj(source, file)
        if _digest(part) != digest:
            raise ValueError(f"wrong checksum: {url}")
        os.replace(part, target)
    finally:
        if os.path.exists(part):
            os.unlink(part)


def update(server, folder):
    """Gets the files of the newest index. Returns the names of the new ones."""
    with net.open_url(f"{server}/index.json") as source:
        index = json.load(source)
    new = [name for name in index if not os.path.exists(os.path.join(folder, name))]
    for name in new:
        _download(f"{server}/{name}", os.path.join(folder, name), index[name])
    path = os.path.join(folder, "index.json")
    with open(f"{path}.new", "w", encoding="utf-8") as file:
        json.dump(index, file)
    os.replace(f"{path}.new", path)
    return new
