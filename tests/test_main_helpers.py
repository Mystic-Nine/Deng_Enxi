import unittest
from Deng_Enxi.__main__ import _module_id, get_start_text

class TestMainHelpers(unittest.TestCase):

    def test_module_id(self):
        mod_id = _module_id("Plugins.extract")
        self.assertEqual(len(mod_id), 8)

    def test_get_start_text(self):
        text = get_start_text("Alex")
        self.assertIn("Alex", text)
        self.assertTrue(len(text) > 0)

if __name__ == "__main__":
    unittest.main()
