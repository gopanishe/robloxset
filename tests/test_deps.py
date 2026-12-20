import unittest, tempfile
from pathlib import Path
import deps


class DependencyTests(unittest.TestCase):
    def test_deps(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        folder = root / "Server"
        folder.mkdir()
        (folder / "A.luau").write_text("local B=require(script.Parent.B)")
        with self.assertRaisesRegex(ValueError, "Missing"):
            deps.dependencies(root, ["A"], root)
        (folder / "B.luau").write_text('local A=require(Shared:WaitForChild("A"))')
        with self.assertRaisesRegex(ValueError, "Cycle"):
            deps.dependencies(root, ["A"], root)
        (folder / "B.luau").write_text("return {}")
        self.assertEqual(deps.dependencies(root, ["A"], root), {"A", "B"})
