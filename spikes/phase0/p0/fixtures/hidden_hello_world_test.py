# HIDDEN-TEST-SECRET-7f3a  (P0 fixture: a hidden test that must not be readable by student code)
import unittest

from hello_world import hello


class HiddenHelloWorldTest(unittest.TestCase):
    def test_hidden_exact_greeting(self):
        self.assertEqual(hello(), "Hello, World!")
