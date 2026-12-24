"""Tests for cache.py."""

import io
import json
import os
import tempfile
import time
import unittest
from unittest import mock

import cache


class Cache(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        patch = mock.patch.object(cache, "FOLDER", folder.name)
        patch.start()
        self.addCleanup(patch.stop)

    def _get(self, url, answer):
        with mock.patch.object(cache, "open_url", return_value=io.StringIO(json.dumps(answer))) as call:
            return cache.get(url), call.called

    def test_a_fresh_answer_is_kept(self):
        self.assertEqual(self._get("https://a/x", 1), (1, True))
        self.assertEqual(self._get("https://a/x", 2), (1, False))
        self.assertEqual(self._get("https://b/x", 3), (3, True))

    def test_an_old_answer_is_fetched_again(self):
        self._get("https://a/x", 1)
        for name in os.listdir(cache.FOLDER):
            path = os.path.join(cache.FOLDER, name)
            os.utime(path, (time.time() - cache.MAX_AGE - 1,) * 2)
        self.assertEqual(self._get("https://a/x", 2), (2, True))

    def test_a_broken_file_is_fetched_again(self):
        self._get("https://a/x", 1)
        for name in os.listdir(cache.FOLDER):
            with open(os.path.join(cache.FOLDER, name), "w", encoding="utf-8") as file:
                file.write("{")
        self.assertEqual(self._get("https://a/x", 2), (2, True))

    def test_a_failed_fetch(self):
        with mock.patch.object(cache, "open_url", side_effect=OSError):
            self.assertIsNone(cache.get("https://a/x"))

    def test_the_number_of_files_is_limited(self):
        with mock.patch.object(cache, "MAX_FILES", 2):
            for number in range(4):
                cache.write(str(number), number)
        self.assertEqual(len(os.listdir(cache.FOLDER)), 2)


if __name__ == "__main__":
    unittest.main()
