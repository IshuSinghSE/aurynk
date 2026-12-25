"""The desktop draws the tray icon, so it must be able to find it from outside the sandbox."""

import importlib.util
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
PREFIX = "io.github.IshuSinghSE.aurynk.tray"


def load_tray_helper():
    fake = mock.MagicMock()
    with mock.patch.dict(sys.modules, {"gi": fake, "gi.repository": fake}):
        spec = importlib.util.spec_from_file_location(
            "aurynk_tray_under_test", ROOT / "scripts" / "aurynk_tray.py"
        )
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    return module


class TestTrayIcon(unittest.TestCase):
    def icon_for(self, style, in_flatpak):
        tray = load_tray_helper()
        helper = tray.TrayHelper.__new__(tray.TrayHelper)
        real_exists = os.path.exists

        def exists(path):
            if path == "/.flatpak-info":
                return in_flatpak
            return real_exists(path)

        with mock.patch.object(helper, "_get_icon_style_from_settings", return_value=style):
            with mock.patch.object(tray.os.path, "exists", side_effect=exists):
                return helper._get_icon_path()

    def test_flatpak_passes_an_icon_name_the_desktop_can_look_up(self):
        self.assertEqual(self.icon_for("default", True), PREFIX)
        self.assertEqual(self.icon_for("white", True), PREFIX + "-white")

    def test_outside_flatpak_a_file_path_is_still_used(self):
        self.assertTrue(self.icon_for("black", False).endswith(PREFIX + "-black.svg"))

    def test_every_style_is_installed_into_the_icon_theme(self):
        meson = (ROOT / "data" / "meson.build").read_text()
        loop = meson.split("foreach variant : tray_variants")[1].split("endforeach")[0]
        self.assertIn("'icons' / 'hicolor' / 'scalable' / 'apps'", loop)

    def test_reads_the_style_from_the_same_folder_the_app_saves_to(self):
        # Flatpak sets XDG_CONFIG_HOME, so the settings are not in ~/.config
        tray = load_tray_helper()
        helper = tray.TrayHelper.__new__(tray.TrayHelper)
        with tempfile.TemporaryDirectory() as config:
            folder = Path(config) / "aurynk"
            folder.mkdir()
            (folder / "settings.json").write_text('{"app": {"tray_icon_style": "white"}}')
            with mock.patch.dict(os.environ, {"XDG_CONFIG_HOME": config}):
                self.assertEqual(helper._get_icon_style_from_settings(), "white")

    def test_rpm_packages_the_theme_icons(self):
        # rpmbuild fails on any installed file that %files does not list
        spec = (ROOT / "rpmbuild" / "SPECS" / "aurynk.spec").read_text()
        self.assertIn("icons/hicolor/scalable/apps/io.github.IshuSinghSE.aurynk*.svg", spec)

    def test_tray_icons_are_square(self):
        # Flatpak refuses to export an icon that is not square
        for icon in sorted((ROOT / "data" / "icons").glob(PREFIX + "*.svg")):
            svg = ElementTree.parse(icon).getroot()
            box = svg.get("viewBox").split()
            with self.subTest(icon=icon.name):
                self.assertEqual(svg.get("width"), svg.get("height"))
                self.assertEqual(box[2], box[3])


if __name__ == "__main__":
    unittest.main()
