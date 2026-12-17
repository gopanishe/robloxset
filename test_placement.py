"""Offline checks. No Roblox session or API access."""

import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock
from placement import upload


class UploadTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.file = Path(tmp.name).resolve() / "test.glb"
        self.file.write_bytes(b"fixture")
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.studio = Mock()
        self.studio.lua.return_value = dict(user=7, creator=7, universe=9, group=False)
        self.perms = dict(
            upload_directories=[str(self.file.parent)],
            permissions=[
                dict(key="open-cloud:asset:" + scope, allowed=True)
                for scope in ("read", "write")
            ],
        )

    def send(self):
        return upload(self.studio, self.db, self.file, "userId:7")

    def test_resume_and_reuse(self):
        approved = dict(assetId="42", moderationResult=dict(moderationState="Approved"))
        self.studio.tool.side_effect = [
            self.perms,
            dict(operationId="x"),
            dict(done=True, response=approved),
        ]
        self.assertEqual(self.send(), "42")
        self.assertEqual(self.send(), "42")
        self.assertEqual(self.studio.tool.call_count, 3)

    def test_permissions(self):
        self.studio.tool.return_value = dict(self.perms, upload_directories=[])
        with self.assertRaises(RuntimeError):
            self.send()
        self.assertEqual(self.studio.tool.call_count, 1)

    def test_unpublished(self):
        self.studio.lua.return_value["universe"] = 0
        with self.assertRaises(RuntimeError):
            self.send()
        self.studio.tool.assert_not_called()

    def test_uncertain_upload(self):
        self.studio.tool.side_effect = [self.perms, TimeoutError(), self.perms]
        with self.assertRaises(TimeoutError):
            self.send()
        with self.assertRaisesRegex(RuntimeError, "uncertain"):
            self.send()
        self.assertEqual(self.studio.tool.call_count, 3)

    def test_asset_formats(self):
        import json

        for num, (suffix, kind, mime) in enumerate(
            [
                (".glb", "Model", "model/gltf-binary"),
                (".png", "Image", "image/png"),
                (".rbxmx", "Animation", "model/x-rbxm"),
            ]
        ):
            self.file = self.file.with_suffix(suffix)
            self.file.write_bytes(suffix.encode())
            approved = dict(
                assetId=str(55 + num), moderationResult=dict(moderationState="Approved")
            )
            self.studio.tool.side_effect = [
                self.perms,
                dict(path="operations/abc"),
                dict(done=True, response=approved),
            ]
            self.assertEqual(self.send(), str(55 + num))
            post = self.studio.tool.call_args_list[-2].kwargs
            self.assertEqual(json.loads(post["body"])["request"]["assetType"], kind)
            self.assertEqual(post["files"][0]["contentType"], mime)
