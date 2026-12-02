import unittest
from core.utils import get_current_time


class UtilsTests(unittest.TestCase):
    def test_current_time_returns_text(self):
        self.assertIsInstance(get_current_time(), str)


if __name__ == "__main__":
    unittest.main()
