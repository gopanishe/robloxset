import runpy
import tempfile
import unittest
from pathlib import Path

import workflow as w


class WorkflowTests(unittest.TestCase):
    def test_graph(self):
        routes = runpy.run_path("robloxset")["routes"]()
        self.assertEqual(len(routes), 60)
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

    def test_context_and_dependencies(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "ROADMAP.md"
            path.write_text(w.roadmap())
            self.assertEqual(w.current(path), "Нет открытых задач")
            plan = "- [ ] P3 hud after=ore Show balance\n- [~] P3 ore Mine\n- [ ] P12 fx Glow\n- [ ] Other"
            path.write_text(plan)
            result = w.current(path)
            for item in ("ждёт ore", "Mine · ожидает приёмки", "Glow · открыто", "Other · открыто"):
                self.assertIn(item, result)
            self.assertNotIn("rs-", result)
            path.write_text(plan.replace("[~]", "[x]"))
            self.assertIn("Show balance · открыто", w.current(path))
            self.assertNotIn("Mine", w.current(path))
            path.write_text(plan + "\n- [ ] P2 ore Duplicate")
            with self.assertRaises(ValueError):
                w.current(path)

    def test_topics(self):

        self.assertEqual(len(w.GATES), len(w.PHASES))
        self.assertEqual(set(w.topics()), set(runpy.run_path("robloxset")["routes"]()))
        for key in w.topics():
            for parent in w.SKILLS[key][-1].split():
                self.assertIn(parent, w.SKILLS)
