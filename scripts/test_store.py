"""Tests of store.py."""

import store


def test_change(tmp_path):
    path = str(tmp_path / "settings.json")
    store.change(path, "a", 1)
    store.change(path, "b", 2)
    assert store.load(path) == {"a": 1, "b": 2}


def test_names(tmp_path):
    path = str(tmp_path / "settings.json")
    assert store.names(path) == []
    store.change(path, "b", 1)
    store.change(path, "a", 2)
    assert store.names(path) == ["a", "b"]
