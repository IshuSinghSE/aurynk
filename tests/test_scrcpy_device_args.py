import unittest

from aurynk.core.scrcpy_runner import _device_args


class Settings:
    def __init__(self, **values):
        self.values = values

    def get(self, _category, key, default=None):
        return self.values.get(key, default)


class TestDeviceArgs(unittest.TestCase):
    def test_defaults_keep_the_device_awake(self):
        self.assertEqual(_device_args(Settings()), ["--stay-awake"])

    def test_view_only_drops_options_scrcpy_refuses_without_control(self):
        settings = Settings(no_control=True, stay_awake=True, turn_screen_off=True)
        self.assertEqual(_device_args(settings), ["--no-control"])

    def test_turn_screen_off(self):
        settings = Settings(stay_awake=False, turn_screen_off=True)
        self.assertEqual(_device_args(settings), ["--turn-screen-off"])

    def test_mirroring_ignores_a_saved_virtual_display_setting(self):
        # Older builds saved this; mirroring must still show the device's screen
        settings = Settings(new_display=True, new_display_app="com.whatsapp")
        self.assertEqual(_device_args(settings), ["--stay-awake"])


if __name__ == "__main__":
    unittest.main()
