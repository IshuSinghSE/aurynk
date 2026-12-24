import unittest
from unittest import mock

from aurynk.core import apps

LISTING = (
    "[server] INFO: Device: [Xiaomi] Redmi\n"
    "[server] INFO: List of apps:\n"
    " * Camera                         com.android.camera\n"
    " - Calculator                     com.miui.calculator\n"
    " - A very long application name that wraps\n"
    "                                  com.example.long\n"
    " - बैंक  App                        in.example.bank\n"
)


class TestAppList(unittest.TestCase):
    def test_installed_apps_come_first_in_name_order(self):
        self.assertEqual(
            [(a.name, a.package, a.system) for a in apps.parse_app_list(LISTING)],
            [
                ("A very long application name that wraps", "com.example.long", False),
                ("Calculator", "com.miui.calculator", False),
                ("बैंक  App", "in.example.bank", False),
                ("Camera", "com.android.camera", True),
            ],
        )

    def test_matches_name_or_package(self):
        app = apps.App("Calculator", "com.miui.calculator", False)
        self.assertTrue(apps.matches(app, "  CALC "))
        self.assertTrue(apps.matches(app, "miui"))
        self.assertTrue(apps.matches(app, ""))
        self.assertFalse(apps.matches(app, "camera"))

    def test_launch_opens_the_app_on_a_virtual_display(self):
        settings = mock.Mock()
        settings.get.side_effect = lambda _c, key, default=None: default
        with mock.patch.object(apps.subprocess, "Popen") as popen:
            apps.launch_app("scrcpy", "SERIAL", "com.miui.calculator", "Calculator", settings)
        cmd = popen.call_args.args[0]
        self.assertEqual(cmd[:3], ["scrcpy", "--serial", "SERIAL"])
        for arg in ("--new-display", "--start-app=com.miui.calculator", "--no-audio"):
            self.assertIn(arg, cmd)
        self.assertEqual(popen.call_args.kwargs["env"]["AURYNK_NOTCH"], "none")


if __name__ == "__main__":
    unittest.main()
