import unittest
from pathlib import Path
from unittest import mock

from aurynk.core import scrcpy_runner
from aurynk.utils.settings import SettingsManager


class TestPhoneFrame(unittest.TestCase):
    def launch_env(self, **values):
        settings = mock.Mock()
        settings.get.side_effect = lambda _c, key, default=None: values.get(key, default)
        env = {}
        with mock.patch.object(scrcpy_runner.subprocess, "Popen"):
            scrcpy_runner._launch_scrcpy(["scrcpy"], env, settings)
        return env

    def test_off_by_default(self):
        self.assertIs(SettingsManager.DEFAULT_SETTINGS["scrcpy"]["phone_frame"], False)
        self.assertEqual(self.launch_env()["AURYNK_FRAME"], "0")

    def test_on_independently_of_the_notch(self):
        env = self.launch_env(phone_frame=True, notch="none")
        self.assertEqual((env["AURYNK_FRAME"], env["AURYNK_NOTCH"]), ("1", "none"))

    def test_phone_hangs_under_the_title_bar_in_a_clear_window(self):
        patch = Path(__file__).parents[1] / "flatpak/patches/scrcpy-notch.patch"
        text = patch.read_text()
        self.assertIn("SDL_WINDOW_TRANSPARENT", text)
        # any colour in clear pixels shows as a milky wash on Wayland
        self.assertIn("screen->bg.r = screen->bg.g = screen->bg.b = 0;", text)
        # the window is shaped to the phone, leaving nothing above or below it
        self.assertEqual(text.count("content_size = get_framed_size(content_size);"), 2)


if __name__ == "__main__":
    unittest.main()
