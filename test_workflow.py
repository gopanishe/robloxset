import unittest, tempfile, runpy
from pathlib import Path
import workflow as w


class WorkflowTests(unittest.TestCase):
    def test_graph(self):
        routes = runpy.run_path("robloxset")["routes"]()
        self.assertEqual(len(routes), 31)
        for key in routes:
            f = Path("skills") / ("rs-" + key) / "SKILL.md"
            self.assertIn("name: rs-" + key + "\n", f.read_text(encoding="utf-8"))
        self.assertEqual(len(w.PHASES), 11)
        for _, _, keys in w.PHASES:
            self.assertTrue(set(keys.split()) <= set(routes))

    def test_progress(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "ROADMAP.md"
            f.write_text(w.roadmap().replace("[ ] 1.", "[~] 1."), encoding="utf-8")
            self.assertIn("Сверь", w.current(f)[0])
            f.write_text(w.roadmap().replace("[ ] 1.", "[x] 1."), encoding="utf-8")
            self.assertIn("rs-prd", w.current(f)[0])

    def test_context(self):
        self.assertEqual(w.hint("check", failed=True)[1], "debug qa")
        self.assertIn("world", w.hint("brief", ["лесной плейс"])[1])
        self.assertIn("mobile", w.hint("guide", ["rs-ui"])[1])
