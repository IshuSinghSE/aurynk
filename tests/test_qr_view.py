import ast
import unittest
from pathlib import Path

SOURCE = Path(__file__).resolve().parent.parent / "aurynk/ui/widgets/qr_view.py"


class TestQRCodeImage(unittest.TestCase):
    def test_uses_the_standard_qr_image(self):
        # The styled (dotted) image is suspected of showing no QR code on some systems (#145)
        tree = ast.parse(SOURCE.read_text(encoding="utf-8"))
        calls = [
            node
            for node in ast.walk(tree)
            if isinstance(node, ast.Call) and getattr(node.func, "attr", None) == "make_image"
        ]
        self.assertEqual([(c.args, c.keywords) for c in calls], [([], [])])
        self.assertNotIn("qrcode.image.styl", SOURCE.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
