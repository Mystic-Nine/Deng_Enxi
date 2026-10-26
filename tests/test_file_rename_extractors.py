import unittest
from Deng_Enxi.Plugins.file_rename import (
    extract_episode_number,
    extract_season_number,
    extract_audio_info,
    extract_quality,
    detect_quality,
)

class TestFileRenameExtractors(unittest.TestCase):

    def test_extract_episode_number(self):
        self.assertEqual(extract_episode_number("MyShow.S02E05.1080p.mkv"), 5)
        self.assertEqual(extract_episode_number("Anime_Episode_12_720p.mp4"), 12)
        self.assertEqual(extract_episode_number("Show.EP24.mkv"), 24)

    def test_extract_season_number(self):
        self.assertEqual(extract_season_number("MyShow.S03E05.1080p.mkv"), 3)
        self.assertEqual(extract_season_number("Show.Season.02.EP01.mp4"), 2)

    def test_extract_audio_info(self):
        info = extract_audio_info("Movie.Hindi.English.Dual.Audio.720p.mkv")
        self.assertIn("Hindi", info)
        self.assertIn("English", info)
        self.assertIn("Dual", info)

    def test_extract_quality(self):
        self.assertEqual(extract_quality("Movie.1080p.WEBRip.mkv"), "1080p")
        self.assertEqual(extract_quality("Show.720p.HDTV.mkv"), "720p")

    def test_detect_quality(self):
        self.assertEqual(detect_quality("Movie.1080p.mkv"), 3)
        self.assertEqual(detect_quality("Movie.4k.mkv"), 6)

if __name__ == "__main__":
    unittest.main()
