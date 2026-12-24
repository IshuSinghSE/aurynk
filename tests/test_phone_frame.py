import unittest
from unittest import mock

from aurynk.core import scrcpy_runner
from aurynk.utils.settings import SettingsManager


class TestPhoneFrame(unittest.TestCase):
    def launch_env(self, **values):
        settings = mock.Mock()
        settings.get.side_effect = lambda _c, key, default=None: values.get(key, default)
        env = {}
        with mock.patch.object(scrcpy_runner.subprocess, "Popen"):
            scrcpy_runner._launch_scrcpy(["scrcpy"], env, settings, "S")
        return env

    def test_off_by_default(self):
        self.assertIs(SettingsManager.DEFAULT_SETTINGS["scrcpy"]["phone_frame"], False)
        self.assertEqual(self.launch_env()["AURYNK_FRAME"], "0")

    def test_on_independently_of_the_notch(self):
        env = self.launch_env(phone_frame=True, notch="none")
        self.assertEqual((env["AURYNK_FRAME"], env["AURYNK_NOTCH"]), ("1", "none"))


if __name__ == "__main__":
    unittest.main()
