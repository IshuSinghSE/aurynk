import ast
import unittest
from pathlib import Path

SOURCE = Path(__file__).resolve().parent.parent / "aurynk/ui/windows/main_window.py"


class Button:
    def __init__(self):
        self.label = None
        self.classes = set()

    def set_label(self, label):
        self.label = label

    def add_css_class(self, name):
        self.classes.add(name)

    def remove_css_class(self, name):
        self.classes.discard(name)


def load(name, namespace):
    # main_window needs a display to import, so run just the method under test
    tree = ast.parse(SOURCE.read_text(encoding="utf-8"))
    func = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == name)
    exec(compile(ast.Module([func], []), str(SOURCE), "exec"), namespace)
    return namespace[name]


class TestUSBStatus(unittest.TestCase):
    def setUp(self):
        self.update = load("_update_usb_status", {"_": lambda text: text})
        self.window = type("Window", (), {})()

    def check(self, state):
        self.window._check_usb_authorization = lambda serial: (state == "device", state)
        return self.update(self.window, self.button, "serial")

    def test_unauthorized_device_is_not_shown_as_connected(self):
        self.button = Button()
        self.assertTrue(self.check("unauthorized"))  # keep polling
        self.assertEqual(self.button.label, "Not authorized")

    def test_status_recovers_once_the_phone_allows_the_computer(self):
        self.button = Button()
        self.check("unauthorized")
        self.assertFalse(self.check("device"))  # stop polling
        self.assertEqual(self.button.label, "Connected")
        self.assertEqual(self.button.classes, {"suggested-action"})

    def test_debugging_off_is_not_shown_as_connected(self):
        self.button = Button()
        self.assertTrue(self.check("not_found"))  # keep polling
        self.assertEqual(self.button.label, "Debugging off")

    def test_looks_up_the_serial_adb_uses_not_the_udev_name(self):
        serial_of = load("_usb_adb_serial", {})
        device = {"serial": "Xiaomi_Redmi_6TI7", "short_serial": "6TI7"}
        self.assertEqual(serial_of(None, device), "6TI7")

    def test_udev_model_underscores_become_spaces(self):
        display = load("_display_model", {})
        self.assertEqual(display("Pixel_10"), "Pixel 10")
        self.assertEqual(display("Pixel 10"), "Pixel 10")
        self.assertIsNone(display(None))


if __name__ == "__main__":
    unittest.main()
