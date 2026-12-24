"""Tests of store.py."""

import store


def test_change(tmp_path):
    path = str(tmp_path / "settings.json")
    store.change(path, "a", 1)
    store.change(path, "b", 2)
    assert store.load(path) == {"a": 1, "b": 2}


def test_remove(tmp_path):
    path = str(tmp_path / "settings.json")
    store.change(path, "a", 1)
    store.change(path, "b", 2)
    assert store.remove(path, "a") is True
    assert store.remove(path, "a") is False
    assert store.load(path) == {"b": 2}
