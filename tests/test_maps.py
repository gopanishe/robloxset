import contextlib
import json
from pathlib import Path
import tempfile
import unittest
import maps
import worldgen


class MapTests(unittest.TestCase):
    def setUp(self):
        stack = self.enterContext(contextlib.ExitStack())
        tmp = stack.enter_context(tempfile.TemporaryDirectory())
        stack.enter_context(contextlib.chdir(tmp))
        self.output = stack.enter_context(
            contextlib.redirect_stdout(__import__("io").StringIO())
        )
        self.folder = maps.DOC / "maps/Port"

    def run_map(self, *args):
        maps.main(args)

    def test_pipeline_and_preservation(self):
        self.run_map("start", "Port")
        path = self.folder / "Stages.md"
        self.assertNotIn("rs-art", path.read_text())
        path.write_text("- [ ] Pier\n- [ ] Harbor")
        self.assertIn("Pier", maps.pending(self.folder))
        path.write_text(path.read_text().replace("[ ]", "[x]", 1))
        Path("ROADMAP.md").write_text("keep")
        self.run_map("start", "Port")
        self.assertEqual(Path("ROADMAP.md").read_text(), "keep")
        self.assertIn("Harbor", maps.pending(self.folder))
        self.assertNotIn("Pier", maps.pending(self.folder))
        self.assertEqual((maps.DOC / "World Design.md").read_text().count("Port]"), 1)

    def test_all_builds(self):
        for kind in worldgen.KINDS:
            self.run_map("build", "Port", kind, "--style", "coastal")
            path = next(self.folder.glob(kind + "-*/Map.rbxmx"))
            count, errors = maps.audit(path, 600)
            self.assertFalse(errors)
            self.assertGreater(count, 0)
            self.assertTrue(maps.audit(path, 0)[1])
            self.assertEqual(worldgen.generate(kind, 2), worldgen.generate(kind, 2))
        self.assertNotEqual(
            worldgen.generate("forest", 1), worldgen.generate("forest", 2)
        )

    def test_custom_layout(self):
        path = Path("parts.json")
        parts = [["Dock", "wood", 1, 0, 3, 5, 1, 10, 0.3, True]]
        path.write_text(json.dumps(parts))
        args = ("build", "Port", "custom", "--layout", str(path), "--style", "twilight")
        self.run_map(*args)
        recipe = next(self.folder.glob("custom-*/Recipe.json"))
        self.assertEqual(json.loads(recipe.read_text())["parts"], parts)
        parts[0][5] = -1
        path.write_text(json.dumps(parts))
        with self.assertRaises(ValueError):
            self.run_map(*args)

    def test_palette(self):
        self.run_map("memory", "--style", "alpine")
        self.run_map("build", "Port", "house")
        path = maps.DOC / "Art Direction.md"
        path.write_text(path.read_text().replace("FFD678", "123ABC"))
        self.run_map("build", "Port", "house")
        self.assertEqual(len(list(self.folder.glob("house-*"))), 2)
        self.assertIn(
            "123ABC",
            [
                json.loads(f.read_text())["palette"]["accent"]
                for f in self.folder.glob("*/Recipe.json")
            ],
        )

    def test_dungeon_connected(self):
        for seed in range(10):
            walls = {
                (x, z)
                for n, _, x, _, z, w, _, d, *_ in worldgen.generate("dungeon", seed)
                if n == "Wall" and max(w, d) == 24
            }
            seen = set()
            queue = [(-48, -48)]
            while queue:
                x, z = queue.pop()
                if (x, z) in seen:
                    continue
                self.assertLessEqual(max(abs(x), abs(z)), 48)
                seen.add((x, z))
                for u, v in [(24, 0), (-24, 0), (0, 24), (0, -24)]:
                    if (x + u / 2, z + v / 2) not in walls:
                        queue.append((x + u, z + v))
            self.assertEqual(len(seen), 25)

    def test_capture_protocol(self):
        self.run_map("start", "Port")
        frames = Path("frames")
        frames.mkdir()
        pair = self.folder / "review-01"
        views = {k: [i, 1, 1, 0, 0, 0] for i, k in enumerate(("spawn", "path", "base"))}
        (self.folder / "Views.json").write_text(json.dumps(views))
        with self.assertRaises(ValueError):
            maps.rubric(self.folder)
        (self.folder / "Rubric.json").write_text('{"Light":3,"Focus":1}')
        for phase in ("before", "after"):
            for name in views:
                (frames / (name + ".png")).write_bytes(b"\x89PNG" + (name + phase).encode())
            self.run_map(
                "capture", "Port", phase, "--studio", "test", "--frames", "frames"
            )
            report = pair / phase / "Report.md"
            report.write_text(
                report.read_text().replace("Light = ?", "Light = 1" if phase == "before" else "Light = 2").replace("Focus = ?", "Focus = 2")
            )
        self.assertEqual(len(list(pair.glob("*/*.png"))), 6)
        with self.assertRaises(SystemExit):
            self.run_map("score", "Port")
        report.write_text(report.read_text().replace("[ ]", "[x]"))
        self.run_map("score", "Port")
        self.assertIn("Изменение 3.75", self.output.getvalue())
        self.assertTrue(maps.verified(pair))
        rubric = pair / "Rubric.json"
        original = rubric.read_text()
        rubric.write_text('{"Light":1,"Focus":1}')
        self.assertFalse(maps.verified(pair))
        with self.assertRaises(ValueError):
            self.run_map("score", "Port")
        rubric.write_text(original)
        (pair / "after/base.png").unlink()
        self.assertFalse(maps.verified(pair))

    def test_map_gates(self):
        self.run_map("start", "Port")
        stages = self.folder / "Stages.md"
        stages.write_text(stages.read_text().replace("[ ]", "[x]"))
        self.assertIn("rs-assets", maps.pending(self.folder))
        (self.folder / "Assets.json").write_text(json.dumps({"queries": {"tree": ["Pine"]}}))
        with self.assertRaises(ValueError):
            self.run_map("select", "Port", "Other")
        self.run_map("select", "Port", "Pine")
        self.assertIn("rs-visual", maps.pending(self.folder))
        self.run_map("select", "Port", "--skip", "wrong scale")
        self.assertIn("rs-visual", maps.pending(self.folder))

    def test_no_symlink(self):
        Path("docs").mkdir()
        Path("docs/roblox").symlink_to(Path.cwd(), target_is_directory=True)
        with self.assertRaises(ValueError):
            maps.memory()
