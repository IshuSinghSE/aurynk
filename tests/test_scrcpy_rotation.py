import unittest
from pathlib import Path

from aurynk.core.scrcpy_runner import _orientation_args

SOURCE = Path(__file__).resolve().parent.parent / "aurynk/core/scrcpy_runner.py"


class TestOrientationArgs(unittest.TestCase):
    def test_saved_rotation_maps_to_display_orientation(self):
        # The old --rotation counted counterclockwise, --display-orientation is clockwise
        self.assertEqual(_orientation_args(0), [])
        self.assertEqual(_orientation_args(1), ["--display-orientation", "270"])
        self.assertEqual(_orientation_args(2), ["--display-orientation", "180"])
        self.assertEqual(_orientation_args(3), ["--display-orientation", "90"])

    def test_removed_option_is_not_passed(self):
        self.assertNotIn('"--rotation"', SOURCE.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
