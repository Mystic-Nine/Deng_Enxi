import unittest
from datetime import timedelta
from Deng_Enxi.Functions.time import format_time_delta

class TestTime(unittest.TestCase):

    def test_format_time_delta(self):
        delta = timedelta(hours=2, minutes=30, seconds=15)
        formatted = format_time_delta(delta)
        self.assertEqual(formatted, "2 hours, 30 minutes, 15 seconds")

        delta_zero = timedelta(seconds=0)
        self.assertEqual(format_time_delta(delta_zero), "0 seconds")

if __name__ == "__main__":
    unittest.main()
