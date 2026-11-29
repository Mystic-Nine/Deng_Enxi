import unittest
import importlib
import glob
import os
from Deng_Enxi.Functions.auto_rename_utils import get_ffmpeg, get_ffprobe
from Deng_Enxi.__main__ import load_all_modules, LOADED_MODULES

class TestFFmpegAndHelpPanels(unittest.TestCase):

    def test_ffmpeg_resolution(self):
        ffmpeg_bin = get_ffmpeg()
        self.assertTrue(ffmpeg_bin, "get_ffmpeg() should return a non-empty binary path")
        self.assertTrue(os.path.exists(ffmpeg_bin) or ffmpeg_bin == "ffmpeg", f"Binary path {ffmpeg_bin} should exist or be in PATH")

    def test_ffprobe_resolution(self):
        ffprobe_bin = get_ffprobe()
        self.assertTrue(ffprobe_bin, "get_ffprobe() should return a non-empty binary string")

    def test_help_panels_formatting(self):
        load_all_modules()
        self.assertGreaterEqual(len(LOADED_MODULES), 18, "All 18 plugins should be loaded")

        header_prefix = "㊀ 𝖯𝗅𝗎𝗀𝗂𝗇 :"
        footer_powered = "〶 𝖯𝗈𝗐𝖾𝗋𝖾𝖽 𝖡𝗒 𝖬𝗒𝗌𝗍𝗂𝖼 𝖭𝗂𝗇𝖾"
        divider = "───────────────────────"

        for mod_name, help_text in LOADED_MODULES.items():
            self.assertIn(header_prefix, help_text, f"Module '{mod_name}' help missing header prefix '{header_prefix}'")
            self.assertIn(footer_powered, help_text, f"Module '{mod_name}' help missing footer '{footer_powered}'")
            self.assertIn(divider, help_text, f"Module '{mod_name}' help missing divider line")
            self.assertIn("✧", help_text, f"Module '{mod_name}' help missing command bullet '✧'")
            self.assertIn("❐ 𝖭𝗈𝗍𝖾 :", help_text, f"Module '{mod_name}' help missing note indicator '❐ 𝖭𝗈𝗍𝖾 :'")

if __name__ == "__main__":
    unittest.main()
