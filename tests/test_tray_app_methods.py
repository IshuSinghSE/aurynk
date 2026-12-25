import ast
import unittest
from pathlib import Path

PACKAGE = Path(__file__).resolve().parent.parent / "aurynk"


def _parse(path):
    return ast.parse((PACKAGE / path).read_text(encoding="utf-8"))


class TestTrayAppMethods(unittest.TestCase):
    def test_app_defines_every_method_the_tray_calls(self):
        listener = next(
            node
            for node in ast.walk(_parse("services/tray_service.py"))
            if isinstance(node, ast.FunctionDef) and node.name == "tray_command_listener"
        )
        called = {
            node.attr
            for node in ast.walk(listener)
            if isinstance(node, ast.Attribute)
            and isinstance(node.value, ast.Name)
            and node.value.id == "app"
        }
        defined = {
            node.name
            for node in ast.walk(_parse("application.py"))
            if isinstance(node, ast.FunctionDef)
        }
        self.assertEqual(called - defined, set())


if __name__ == "__main__":
    unittest.main()
