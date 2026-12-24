"""Tests for title.py."""

import unittest

import title


class Shorten(unittest.TestCase):
    def test_limits(self):
        for text, limit, expected in (("abc", 3, "abc"), ("abcd", 3, "ab…"), ("abcd", 1, "…"), ("", 1, "")):
            self.assertEqual(title.shorten(text, limit), expected)


if __name__ == "__main__":
    unittest.main()
