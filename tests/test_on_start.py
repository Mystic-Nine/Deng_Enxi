import unittest
import os
import json
from Deng_Enxi.Functions.on_start import (
    save_restart_data,
    load_restart_data,
    clear_restart_data,
    RESTART_DATA_FILE,
)

class TestOnStart(unittest.TestCase):

    def tearDown(self):
        clear_restart_data()

    def test_restart_data_flow(self):
        save_restart_data(12345, 6789)
        data = load_restart_data()
        self.assertIsNotNone(data)
        self.assertEqual(data["chat_id"], 12345)
        self.assertEqual(data["message_id"], 6789)

        clear_restart_data()
        self.assertIsNone(load_restart_data())

if __name__ == "__main__":
    unittest.main()
