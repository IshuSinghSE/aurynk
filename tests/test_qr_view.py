import unittest
from pathlib import Path

SOURCE = Path(__file__).resolve().parent.parent / "aurynk/ui/widgets/qr_view.py"


class TestQRCodeImage(unittest.TestCase):
    def test_uses_the_dotted_design_with_a_plain_fallback(self):
        text = SOURCE.read_text(encoding="utf-8")
        self.assertIn("module_drawer=CircleModuleDrawer()", text)
        # without the optional styling modules a QR code must still appear
        self.assertIn("qr.make_image()", text)


if __name__ == "__main__":
    unittest.main()
