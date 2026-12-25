import base64
import os
import tempfile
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


def _line(package, system, name, icon=b""):
    fields = [package, system, base64.b64encode(name.encode()).decode()]
    return "\t".join([*fields, base64.b64encode(icon).decode()]) + "\n"


class TestIcons(unittest.TestCase):
    OUTPUT = (
        "some warning from the device\n"
        + _line("com.android.camera", "1", "Camera", b"png1")
        + _line("com.example.app", "0", "बैंक")
        + "com.broken\t0\t!!!\t\n"
    )

    def test_parses_names_and_icons_installed_first(self):
        found = apps.parse_helper_output(self.OUTPUT)
        self.assertEqual(
            found,
            [
                apps.App("बैंक", "com.example.app", False, b""),
                apps.App("Camera", "com.android.camera", True, b"png1"),
            ],
        )

    def test_cache_survives_a_new_wireless_port(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, XDG_CACHE_HOME=d):
            apps.save_cache("192.168.1.4:40001", self.OUTPUT)
            self.assertEqual(len(apps.load_cache("192.168.1.4:40999")), 2)
            self.assertEqual(apps.load_cache("192.168.1.5:40001"), [])

    def test_helper_is_found_inside_packages(self):
        for variable in ("SNAP", "APPDIR"):
            wanted = "/pkg/usr/share/aurynk/helper/app-icons.jar"
            with mock.patch.dict(os.environ, {variable: "/pkg"}, clear=True):
                with mock.patch.object(apps.os.path, "isfile", lambda p: p == wanted):
                    self.assertEqual(apps.helper_path(), wanted, variable)

    def test_packaging_builds_the_helper(self):
        root = os.path.join(os.path.dirname(__file__), "..")
        for name in (
            "flatpak/io.github.IshuSinghSE.aurynk.yml",
            ".github/workflows/build.yml",
            "snapcraft.yaml",
        ):
            with open(os.path.join(root, name), encoding="utf-8") as f:
                self.assertIn("build.sh", f.read(), name)


if __name__ == "__main__":
    unittest.main()
