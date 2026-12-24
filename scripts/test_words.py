"""Tests for words.py."""

import unittest

import words


class Initials(unittest.TestCase):
    def test_names(self):
        for name, expected in (("Ada Lovelace", "AL"), ("ada", "A"), ("  two  spaces ", "TS"), ("", "")):
            self.assertEqual(words.initials(name), expected)


if __name__ == "__main__":
    unittest.main()
