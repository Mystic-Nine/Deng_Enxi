from Deng_Enxi.Plugins.encode import apply_user_settings_to_cmd
import shlex
import unittest

class TestEncodeParser(unittest.TestCase):
    def test_apply_settings(self):
        cmd_str = 'ffmpeg -i input.mp4 -preset superfast -c:v libx264 -crf 23 -vf "scale=1920:1080" -c:a aac -b:a 128k -pix_fmt yuv420p output.mp4 -y'
        cmd_list = shlex.split(cmd_str)
        settings = {
            "vcodec": "libx265",
            "acodec": "Opus",
            "abitrate": "96k",
            "preset": "fast",
            "crf": 20,
            "tune": "film"
        }
        res = apply_user_settings_to_cmd(cmd_list, settings)
        self.assertIn("libx265", res)
        self.assertIn("libopus", res)
        self.assertIn("96k", res)
        self.assertIn("fast", res)
        self.assertIn("20", res)
        self.assertIn("-tune", res)
        self.assertIn("film", res)

    def test_copy_vcodec(self):
        cmd_str = 'ffmpeg -i input.mp4 -preset superfast -c:v libx264 -crf 23 -vf "scale=1920:1080" -c:a aac -b:a 128k -pix_fmt yuv420p output.mp4 -y'
        cmd_list = shlex.split(cmd_str)
        settings = {
            "vcodec": "copy",
            "acodec": "mp3",
            "abitrate": "192k",
            "preset": "fast",
            "crf": 20,
            "tune": "none"
        }
        res = apply_user_settings_to_cmd(cmd_list, settings)
        self.assertIn("copy", res)
        self.assertIn("libmp3lame", res)
        self.assertIn("192k", res)
        self.assertNotIn("-preset", res)
        self.assertNotIn("-crf", res)
        self.assertNotIn("-vf", res)
        self.assertNotIn("-pix_fmt", res)

if __name__ == '__main__':
    unittest.main()
