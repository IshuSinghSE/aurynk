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

    def test_virtual_display(self):
        settings = Settings(stay_awake=False, new_display=True)
        self.assertEqual(_device_args(settings), ["--new-display"])

    def test_virtual_display_opens_the_chosen_app(self):
        settings = Settings(stay_awake=False, new_display=True, new_display_app=" com.whatsapp ")
        self.assertEqual(_device_args(settings), ["--new-display", "--start-app=com.whatsapp"])

    def test_app_is_skipped_when_it_cannot_apply(self):
        for values in (
            {"new_display": False},
            {"new_display": True, "no_control": True},
            {"new_display": True, "new_display_app": "not a package"},
        ):
            values.setdefault("new_display_app", "com.whatsapp")
            args = _device_args(Settings(**values))
            self.assertFalse([a for a in args if a.startswith("--start-app")], values)


if __name__ == "__main__":
    unittest.main()
