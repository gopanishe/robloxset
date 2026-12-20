import runpy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


class CodexSkillsTests(unittest.TestCase):
    def test_sync_and_preserve_edits(self):
        root = Path(__file__).resolve().parents[1]
        cli = runpy.run_path(str(root / "robloxset"))
        home = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        target = home / ".agents" / "skills"
        sync = cli["codex_skills"]
        with patch.object(Path, "home", return_value=home), patch.dict(
            sync.__globals__, KIT=home / "kit"
        ), patch("builtins.print"):
            sync()
            self.assertFalse(target.exists())
            sync(sync=True)
            self.assertEqual(len(list(target.glob("rs-*/SKILL.md"))), 60)
            skill = target / "rs-director" / "SKILL.md"
            self.assertEqual(skill.read_bytes(), (root / "skills/rs-director/SKILL.md").read_bytes())
            skill.write_text("custom")
            sync(sync=True)
            self.assertEqual(skill.read_text(), "custom")
