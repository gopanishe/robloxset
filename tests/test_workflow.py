import runpy
import tempfile
import unittest
from pathlib import Path

import workflow as w


class WorkflowTests(unittest.TestCase):
    def test_graph(self):
        routes = runpy.run_path("robloxset")["routes"]()
        self.assertEqual(len(routes), 58)
        for key in routes:
            f = Path("skills") / ("rs-" + key) / "SKILL.md"
            self.assertIn("name: rs-" + key + "\n", f.read_text(encoding="utf-8"))
        self.assertEqual(len(w.PHASES), 11)
        for _, _, keys in w.PHASES:
            self.assertTrue(set(keys.split()) <= set(routes))

    def test_original_mesh_guidance(self):
        for file in ("AGENTS.md", "ROUTER.md", "skills/rs-assets/SKILL.md", "skills/rs-world/SKILL.md"):
            self.assertIn("WedgePart", Path(file).read_text(encoding="utf-8"))
        self.assertIn("WedgePart", w.SKILLS["assets"][3])
        self.assertIn("точную ошибку", w.hint("place", failed=True)[0])
        self.assertIn("временное превью", w.hint("place", ["--export", "scene.lua"])[0])
        self.assertNotIn("временное превью", w.hint("place", ["--export", "scene.lua", "--ids", "ids.json"])[0])

    def test_progress(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "ROADMAP.md"
            f.write_text(w.roadmap().replace("[ ] 1.", "[~] 1."), encoding="utf-8")
            self.assertIn("Сверь", w.current(f)[0])
            f.write_text(w.roadmap().replace("[ ] 1.", "[x] 1."), encoding="utf-8")
            self.assertIn("rs-prd", w.current(f)[0])

    def test_context(self):
        self.assertEqual(w.hint("check", failed=True)[1], "debug qa")
        self.assertIn("world", w.hint("brief", ["лесной плейс", "--topic", "world"])[1])
        self.assertIn("mobile", w.hint("guide", ["rs-ui"])[1])

    def test_dependency_order_and_gate(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "ROADMAP.md"
            plan = w.roadmap().replace("[ ] 1.", "[x] 1.").replace("[ ] 2.", "[x] 2.")
            plan += "- [ ] P3 hud after=ore Show balance\n- [ ] P3 ore Mine\n"
            path.write_text(plan)
            self.assertIn("Mine", w.current(path)[0])
            path.write_text(plan.replace("[ ] P3 ore", "[~] P3 ore"))
            self.assertEqual(w.current(path)[1], "director qa")
            plan = plan.replace("[ ] P3 ore", "[x] P3 ore")
            path.write_text(plan)
            self.assertIn("Show balance", w.current(path)[0])
            path.write_text(plan.replace("[ ] P3", "[x] P3"))
            self.assertIn(w.GATES[2], w.current(path)[0])
            path.write_text(plan.replace("after=ore", "after=hud"))
            self.assertEqual(w.current(path)[1], "triage plan")

    def test_topics(self):
        import brief

        self.assertEqual(len(w.GATES), len(w.PHASES))
        self.assertEqual(set(w.topics()), set(runpy.run_path("robloxset")["routes"]()))
        for key in w.topics():
            self.assertIn(key, brief.choose("", [key]))
            for parent in w.SKILLS[key][-1].split():
                self.assertIn(parent, w.SKILLS)
