import unittest
import asyncio
from Deng_Enxi.Functions.auto_rename_utils import (
    humanbytes,
    TimeFormatter,
    convert,
    get_readable_time,
    get_seconds,
)

class TestAutoRenameUtils(unittest.TestCase):

    def test_humanbytes(self):
        self.assertEqual(humanbytes(0), "")
        self.assertIn("Kʙ", humanbytes(2048))
        self.assertIn("Mʙ", humanbytes(2 * 1024 * 1024))
        self.assertIn("Gʙ", humanbytes(2 * 1024 * 1024 * 1024))

    def test_time_formatter(self):
        # 1000 ms = 1 s
        self.assertEqual(TimeFormatter(1000), "1ꜱ")
        # 61000 ms = 1 m, 1 s
        self.assertEqual(TimeFormatter(61000), "1ᴍ, 1ꜱ")

    def test_convert(self):
        # 3661 seconds = 1:01:01
        self.assertEqual(convert(3661), "1:01:01")
        # 65 seconds = 0:01:05
        self.assertEqual(convert(65), "0:01:05")

    def test_get_readable_time(self):
        self.assertEqual(get_readable_time(3661), "1h: 1m: 1s")

    def test_get_seconds(self):
        loop = asyncio.get_event_loop()
        res_sec = loop.run_until_complete(get_seconds("10s"))
        self.assertEqual(res_sec, 10)

        res_min = loop.run_until_complete(get_seconds("2min"))
        self.assertEqual(res_min, 120)

        res_hour = loop.run_until_complete(get_seconds("1h"))
        self.assertEqual(res_hour, 3600)

        res_day = loop.run_until_complete(get_seconds("1d"))
        self.assertEqual(res_day, 86400)

if __name__ == "__main__":
    unittest.main()
