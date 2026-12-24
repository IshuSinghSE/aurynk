import ast
import unittest
from pathlib import Path

PACKAGE = Path(__file__).resolve().parent.parent / "aurynk"


class TestGTypeRegistration(unittest.TestCase):
    def test_named_gtypes_are_not_defined_inside_functions(self):
        # A GType name can be registered only once per process, so a class with a
        # fixed __gtype_name__ inside a function crashes on the second call.
        offenders = set()
        for path in PACKAGE.rglob("*.py"):
            for func in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if not isinstance(func, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    continue
                for node in ast.walk(func):
                    if isinstance(node, ast.ClassDef) and any(
                        isinstance(target, ast.Name) and target.id == "__gtype_name__"
                        for stmt in node.body
                        if isinstance(stmt, ast.Assign)
                        for target in stmt.targets
                    ):
                        offenders.add(f"{path.name}: {node.name}")
        self.assertEqual(offenders, set())


if __name__ == "__main__":
    unittest.main()
