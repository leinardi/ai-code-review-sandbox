"""Tests for chunks.py."""

import unittest

import chunks


class Chunks(unittest.TestCase):
    def test_groups(self):
        for items, expected in (([], []), ([1], [[1]]), ([1, 2], [[1, 2]]), ([1, 2, 3], [[1, 2], [3]])):
            self.assertEqual(chunks.chunks(items, 2), expected)

    def test_a_wrong_size(self):
        with self.assertRaises(ValueError):
            chunks.chunks([1], 0)


if __name__ == "__main__":
    unittest.main()
