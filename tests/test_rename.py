import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from Deng_Enxi.Functions.auto_rename_utils import convert


class TestRenameDurationAndSettings(unittest.TestCase):

    def test_convert_time_formatting(self):
        # Verify convert function outputs HH:MM:SS
        self.assertEqual(convert(0), "0:00:00")
        self.assertEqual(convert(1), "0:00:01")
        self.assertEqual(convert(65), "0:01:05")
        self.assertEqual(convert(3665), "1:01:05")

    def test_duration_rounding_logic(self):
        def process_raw_duration(raw_duration):
            if raw_duration > 0:
                return max(1, int(round(raw_duration)))
            return 0

        self.assertEqual(process_raw_duration(0), 0)
        self.assertEqual(process_raw_duration(0.2), 1)
        self.assertEqual(process_raw_duration(0.6), 1)
        self.assertEqual(process_raw_duration(1.4), 1)
        self.assertEqual(process_raw_duration(1.5), 2)
        self.assertEqual(process_raw_duration(10.8), 11)

    def test_send_as_setting_mapping(self):
        def get_media_preference_from_settings(user_settings, fallback_preference):
            send_as_setting = user_settings.get("send_as") if user_settings else None
            if send_as_setting:
                return send_as_setting.lower()
            return fallback_preference

        # Video setting in panel -> "video"
        self.assertEqual(get_media_preference_from_settings({"send_as": "Video"}, "document"), "video")
        # Document setting in panel -> "document"
        self.assertEqual(get_media_preference_from_settings({"send_as": "Document"}, "video"), "document")
        # Empty/None settings -> fallback
        self.assertEqual(get_media_preference_from_settings({}, "video"), "video")
        self.assertEqual(get_media_preference_from_settings(None, "video"), "video")


if __name__ == "__main__":
    unittest.main()
