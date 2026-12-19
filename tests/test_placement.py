import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from placement import receipt


class ReceiptTests(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.file = root / "test.glb"
        self.file.write_bytes(b"fixture")
        self.db = root / "imports.db"

    def record(self, *args, owner="userId:7"):
        with contextlib.redirect_stdout(io.StringIO()) as output:
            receipt([owner, str(self.file), *args], self.db)
        return output.getvalue().strip()

    def test_resume_and_reuse(self):
        self.assertEqual(json.loads(self.record())["state"], "new")
        self.record("--reserve")
        self.assertEqual(
            json.loads(self.record("--operation", "x"))["state"], "pending"
        )
        self.record("--approved", "42")
        self.assertEqual(json.loads(self.record())["asset"], "42")

    def test_owner(self):
        self.record("--reserve")
        self.assertEqual(json.loads(self.record(owner="groupId:7"))["state"], "new")

    def test_uncertain(self):
        self.record("--reserve")
        self.assertEqual(json.loads(self.record())["state"], "uncertain")
        with self.assertRaises(ValueError):
            self.record("--reserve")

    def test_conflict(self):
        self.record("--reserve")
        self.record("--operation", "x")
        with self.assertRaises(ValueError):
            self.record("--operation", "y")

    def test_content_change(self):
        self.record("--reserve")
        self.file.write_bytes(b"other")
        self.assertEqual(json.loads(self.record())["state"], "new")
