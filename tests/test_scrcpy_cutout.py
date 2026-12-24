import unittest
from pathlib import Path
from unittest import mock

from aurynk.core import scrcpy_runner

PREFIX = "com.android.internal.display.cutout.emulation."
ROOT = Path(__file__).resolve().parent.parent


class TestDeviceCutout(unittest.TestCase):
    def run_overlay(self, name, enable):
        with mock.patch.object(scrcpy_runner.subprocess, "run") as run:
            run.return_value.returncode = 0
            done = scrcpy_runner._set_device_cutout("adb", "SERIAL", name, enable)
        return done, [c.args[0] for c in run.call_args_list]

    def test_enable_replaces_other_cutouts(self):
        done, calls = self.run_overlay("tall", True)
        self.assertTrue(done)
        self.assertEqual(
            calls,
            [
                [
                    "adb",
                    "-s",
                    "SERIAL",
                    "shell",
                    "cmd",
                    "overlay",
                    "enable-exclusive",
                    "--category",
                    PREFIX + "tall",
                ]
            ],
        )

    def test_disable(self):
        _, calls = self.run_overlay("hole", False)
        self.assertEqual(
            calls, [["adb", "-s", "SERIAL", "shell", "cmd", "overlay", "disable", PREFIX + "hole"]]
        )

    def test_unknown_names_never_reach_the_device_shell(self):
        for name in ("", "hole; reboot"):
            self.assertEqual(self.run_overlay(name, True), (False, []))


class TestNotchPatch(unittest.TestCase):
    def test_every_preset_in_settings_is_drawn_by_the_patch(self):
        patch = (ROOT / "flatpak/patches/scrcpy-notch.patch").read_text(encoding="utf-8")
        for name in scrcpy_runner.NOTCH_PRESETS:
            self.assertIn(f'{{"{name}",', patch)


if __name__ == "__main__":
    unittest.main()
