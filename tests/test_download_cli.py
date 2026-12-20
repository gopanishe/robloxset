import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class DownloadCLI(unittest.TestCase):
    def invoke(self, home, *args):
        return subprocess.run(
            [sys.executable, Path(__file__).resolve().parents[1] / "robloxset", *args],
            env={**os.environ, "ROBLOXSET_HOME": home},
            text=True, capture_output=True, timeout=10,
        )

    def test_empty_search_does_not_install(self):
        with tempfile.TemporaryDirectory() as home:
            result = self.invoke(home, "assets", "tree")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("download-assets", result.stderr)
            self.assertFalse(list(Path(home).iterdir()))

    def test_foreground_reports_invalid_dependency(self):
        with tempfile.TemporaryDirectory() as home:
            (Path(home) / "pypng.whl").write_bytes(b"invalid")
            result = self.invoke(home, "download-assets", "--wait-assets")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("checksum", result.stderr)
