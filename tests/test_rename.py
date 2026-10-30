import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from Deng_Enxi.Functions.auto_rename_utils import convert


class TestRenameDurationAndSettings(unittest.IsolatedAsyncioTestCase):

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

    async def test_database_settings_sync(self):
        from Deng_Enxi.Database.rename_db import Seishiro

        with patch("motor.motor_asyncio.AsyncIOMotorClient") as mock_client:
            db_instance = Seishiro("mongodb://localhost:27017", "test_db")
            mock_col = AsyncMock()
            db_instance.col = mock_col

            # Case 1: user set media_preference to "video"
            mock_col.find_one.return_value = {"_id": 123, "media_preference": "video"}
            settings = await db_instance.get_user_settings(123)
            self.assertEqual(settings["send_as"], "Video")
            pref = await db_instance.get_media_preference(123)
            self.assertEqual(pref, "video")

            # Case 2: set_user_setting updates send_as to "Document"
            await db_instance.set_user_setting(123, "send_as", "Document")
            mock_col.update_one.assert_called_with(
                {"_id": 123},
                {"$set": {"user_settings.send_as": "Document", "media_preference": "document"}},
                upsert=True
            )

            # Case 3: set_media_preference updates media_preference to "video"
            await db_instance.set_media_preference(123, "video")
            mock_col.update_one.assert_called_with(
                {"_id": 123},
                {"$set": {"media_preference": "video", "user_settings.send_as": "Video"}},
                upsert=True
            )


if __name__ == "__main__":
    unittest.main()
