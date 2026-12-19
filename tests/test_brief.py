import unittest, tempfile
from pathlib import Path
import brief


class BriefTests(unittest.TestCase):
    def test_codex_selects(self):
        for task in ("трейлер", "катсцена", "модель дома", "система торговли"):
            self.assertEqual(brief.choose(task), ["director"])
        self.assertEqual(
            brief.choose("магазин", ["shop", "ui", "shop"]), ["shop", "ui", "economy", "qa", "ux", "mobile", "visual"]
        )

    def test_scene(self):
        for task in ("сделай карту", "пещера из ассетов", "build a map"):
            self.assertEqual(brief.choose(task), ["world", "art", "assets", "visual"])
        for forced in ([], ["world"], ["world", "art"], ["art"]):
            result = brief.choose("Сделай карту в стиле Steal an Egg", forced)
            self.assertEqual(set(result), {"world", "art", "assets", "visual"})
            self.assertEqual(len(result), 4)
        self.assertIn("art", brief.choose("", ["procedural"]))
        self.assertEqual(brief.choose("", ["systems"]), ["systems", "network", "qa"])

    def test_profiles(self):
        for topic in ("арена", "лес", "город", "обби", "освещение"):
            self.assertTrue(brief.world_profiles(topic))

    def test_deps(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        folder = root / "Server"
        folder.mkdir()
        (folder / "A.luau").write_text("local B=require(script.Parent.B)")
        with self.assertRaisesRegex(ValueError, "Missing"):
            brief.dependencies(root, ["A"], root)
        (folder / "B.luau").write_text('local A=require(Shared:WaitForChild("A"))')
        with self.assertRaisesRegex(ValueError, "Cycle"):
            brief.dependencies(root, ["A"], root)
        (folder / "B.luau").write_text("return {}")
        self.assertEqual(brief.dependencies(root, ["A"], root), {"A", "B"})
