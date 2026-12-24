"""Tests for pages.py."""

import unittest

import pages


class Pages(unittest.TestCase):
    def test_groups(self):
        for items, expected in (([], []), ([1], [[1]]), ([1, 2], [[1, 2]]), ([1, 2, 3], [[1, 2], [3]])):
            self.assertEqual(pages.pages(items, 2), expected)

    def test_a_wrong_size(self):
        with self.assertRaises(ValueError):
            pages.pages([1], 0)
        with self.assertRaises(ValueError):
            pages.pages([1], -1)


if __name__ == "__main__":
    unittest.main()
