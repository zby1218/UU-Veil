"""Exercise X11 key timestamps without grabbing the desktop or changing output."""
import unittest

from engine import DoubleHome


class TestDoubleHome(unittest.TestCase):
    def setUp(self):
        self.key = DoubleHome()

    def tap(self, timestamp):
        result = self.key.press(timestamp)
        self.key.release()
        return result

    def test_separate_taps(self):
        self.assertFalse(self.tap(1000))
        self.assertTrue(self.tap(1600))

    def test_auto_repeat(self):
        self.assertFalse(self.key.press(1000))
        self.assertFalse(self.key.press(1100))
        self.assertFalse(self.key.press(1210))

    def test_slow_then_fast(self):
        self.assertFalse(self.tap(1000))
        self.assertFalse(self.tap(1601))
        self.assertTrue(self.tap(1820))

    def test_timestamp_wrap(self):
        self.assertFalse(self.tap(0xffffffd0))
        self.assertTrue(self.tap(0x50))

    def test_debounce(self):
        self.assertFalse(self.tap(900))
        self.assertFalse(self.tap(901))
