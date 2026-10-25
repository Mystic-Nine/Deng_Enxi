import unittest
import os
import re
from Deng_Enxi.Plugins.file_rename import extract_episode_number, extract_season_number, extract_quality, extract_audio_info
from Deng_Enxi.Plugins.auto_rename import parse_telegram_range_link

class TestRenameUtils(unittest.TestCase):

    def test_extract_episode_number(self):
        self.assertEqual(extract_episode_number("Naruto.S01E05.720p.mkv"), 5)
        self.assertEqual(extract_episode_number("Bleach Episode 12 1080p.mp4"), 12)
        self.assertEqual(extract_episode_number("One_Piece_EP1000.mkv"), 1000)

    def test_extract_season_number(self):
        self.assertEqual(extract_season_number("Naruto.S01E05.720p.mkv"), 1)
        self.assertEqual(extract_season_number("Movie Season 2 Ep 3.mkv"), 2)

    def test_extract_quality(self):
        self.assertEqual(extract_quality("Movie.1080p.WEB-DL.mkv"), "1080p")
        self.assertEqual(extract_quality("Show.720p.HD.mkv"), "720p")

    def test_parse_telegram_range_link(self):
        chat, start, end = parse_telegram_range_link("https://t.me/c/123456789/10-20")
        self.assertEqual(chat, -100123456789)
        self.assertEqual(start, 10)
        self.assertEqual(end, 20)

        chat_pub, start_pub, end_pub = parse_telegram_range_link("t.me/mychannel/15-25")
        self.assertEqual(chat_pub, "mychannel")
        self.assertEqual(start_pub, 15)
        self.assertEqual(end_pub, 25)

    def test_filename_extension_preservation(self):
        custom_name = "My Renamed Movie"
        orig_file_name = "original.movie.1080p.mkv"
        _, orig_ext = os.path.splitext(orig_file_name)
        if not os.path.splitext(custom_name)[1] and orig_ext:
            custom_name = f"{custom_name}{orig_ext}"
        self.assertEqual(custom_name, "My Renamed Movie.mkv")

if __name__ == '__main__':
    unittest.main()
