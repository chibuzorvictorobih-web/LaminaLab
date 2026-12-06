import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest


APP = Path(__file__).resolve().parents[1] / "app.py"


class AppTests(unittest.TestCase):
    def test_default_custom_and_invalid_thickness(self):
        app = AppTest.from_file(str(APP)).run()
        self.assertFalse(app.exception)
        self.assertEqual(app.metric[0].value, "1 mm")
        self.assertEqual(len(app.get("download_button")), 2)

        app.selectbox[1].select("Custom stack").run()
        app.text_input[0].set_value("0")
        app.text_input[1].set_value("1")
        app.button[0].click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.metric[1].value, "135 GPa")
        self.assertEqual(app.metric[2].value, "6.7%")

        app.text_input[1].set_value("0")
        app.button[0].click().run()
        self.assertFalse(app.exception)
        self.assertIn("positive", app.error[0].value)
