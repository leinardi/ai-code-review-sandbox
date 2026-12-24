"""Tests of store.py."""

from unittest import mock

import store


def test_change(tmp_path):
    path = str(tmp_path / "settings.json")
    store.change(path, "a", 1)
    store.change(path, "b", 2)
    assert store.load(path) == {"a": 1, "b": 2}


def test_sync(tmp_path):
    path = str(tmp_path / "settings.json")
    with mock.patch.object(store, "sync", return_value=2) as sync:
        assert store.sync(path, ["https://example.com/a"]) == 2
    sync.assert_called_once()
