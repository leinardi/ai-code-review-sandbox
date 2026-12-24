"""Tests of mirror.py, with a folder in place of the server."""

import json

import mirror


def serve(folder, files):
    folder.mkdir()
    for name, content in files.items():
        (folder / name).write_bytes(content)
    digests = {name: mirror._digest(folder / name) for name in files}
    (folder / "index.json").write_text(json.dumps(digests), encoding="utf-8")
    return folder.as_uri()


def test_update(tmp_path):
    url = serve(tmp_path / "server", {"a": b"one", "b": b"two"})
    (tmp_path / "mirror").mkdir()
    assert mirror.update(url, tmp_path / "mirror") == ["a", "b"]
    assert (tmp_path / "mirror/b").read_bytes() == b"two"


def test_resume(tmp_path):
    url = serve(tmp_path / "server", {"a": b"one", "b": b"two"})
    (tmp_path / "mirror").mkdir()
    (tmp_path / "mirror/b.part").write_bytes(b"tw")
    mirror.update(url, tmp_path / "mirror")
    for part in (tmp_path / "mirrors").glob("*"):
        assert part.read_bytes() in (b"one", b"two")
