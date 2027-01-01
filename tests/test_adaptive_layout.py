import sys
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gtk

if not Gdk.Display.get_default():
    raise unittest.SkipTest("needs a display")

from aurynk.ui.widgets.pin_entry import PinEntryBox
from aurynk.ui.windows.main_window import AurynkWindow

# test_usb_monitor replaces gi with a mock for the whole run, so keep the real one
REAL_GI = {name: m for name, m in sys.modules.items() if name == "gi" or name.startswith("gi.")}

PHONE_WIDTH = 360

DEVICE = {
    "name": "A phone with a very long name that cannot fit",
    "manufacturer": "Manufacturer",
    "model": "Model",
    "android_version": "16",
}


def min_width(widget):
    return widget.measure(Gtk.Orientation.HORIZONTAL, -1)[0]


class TestAdaptiveLayout(unittest.TestCase):
    def setUp(self):
        real_gi = patch.dict(sys.modules, REAL_GI)
        real_gi.start()
        self.addCleanup(real_gi.stop)
        Adw.init()

    def make_row(self, narrow):
        window = SimpleNamespace(
            _narrow=narrow,
            _layout_device_row=AurynkWindow._layout_device_row,
            _on_status_clicked=None,
            _on_mirror_clicked=None,
            _on_apps_clicked=None,
        )
        with patch.object(Gtk.Button, "connect"):
            return AurynkWindow._create_device_row(window, dict(DEVICE))

    def cell(self, row):
        cell = row.get_layout_manager().get_layout_child(row._status_box)
        return cell.get_column(), cell.get_row(), cell.get_column_span()

    def test_buttons_move_below_the_name_and_back(self):
        row = self.make_row(narrow=False)
        self.assertEqual(self.cell(row), (2, 0, 1))
        AurynkWindow._layout_device_row(row, True)
        self.assertEqual(self.cell(row), (0, 1, 2))
        AurynkWindow._layout_device_row(row, False)
        self.assertEqual(self.cell(row), (2, 0, 1))

    def test_narrow_row_fits_a_phone(self):
        # The device list keeps a 12px margin on each side
        self.assertLessEqual(min_width(self.make_row(narrow=True)), PHONE_WIDTH - 24)

    def test_long_button_labels_do_not_widen_a_narrow_row(self):
        row = self.make_row(narrow=True)
        for button in row._wide_buttons:
            button.set_label("A very long translation of this button")
        self.assertLessEqual(min_width(row), PHONE_WIDTH - 24)

    def test_child_order_does_not_depend_on_layout(self):
        # tray_service finds the labels by child order: icon, info, buttons
        for narrow in (False, True):
            row = self.make_row(narrow)
            info = row.get_first_child().get_next_sibling()
            self.assertIs(info, row._info_box)
            self.assertIs(info.get_next_sibling(), row._status_box)

    def test_pairing_code_fits_a_phone(self):
        # The dialog and its page each keep a 12px margin on both sides
        self.assertLessEqual(min_width(PinEntryBox(6, "Code")), PHONE_WIDTH - 48)


if __name__ == "__main__":
    unittest.main()
