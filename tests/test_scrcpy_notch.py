import unittest
from pathlib import Path

from aurynk.core import scrcpy_runner

ROOT = Path(__file__).resolve().parent.parent


class TestNotchPatch(unittest.TestCase):
    def test_every_preset_in_settings_is_drawn_by_the_patch(self):
        patch = (ROOT / "flatpak/patches/scrcpy-notch.patch").read_text(encoding="utf-8")
        for name in scrcpy_runner.NOTCH_PRESETS:
            self.assertIn(f'{{"{name}",', patch)


if __name__ == "__main__":
    unittest.main()
