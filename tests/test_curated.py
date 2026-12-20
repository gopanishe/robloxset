import hashlib
import io
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import curated


class CuratedTests(unittest.TestCase):
    def test_partial_download_and_repeat(self):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as archive:
            for name, data in {
                "INDEX.md": "test",
                "Models/CATALOG.csv": "asset,path\nTree,Models/Tree.glb\nRock,Models/Rock.glb\n",
                "Models/Tree.glb": "model",
            }.items():
                archive.writestr(
                    "LihFolk Asset Pack/" + name, data, zipfile.ZIP_DEFLATED
                )
        block = buf.getvalue()[: archive.start_dir]
        manifest = {
            "blocks": [[10, 10 + len(block), hashlib.sha256(block).hexdigest()]],
            "selection": {"Models/CATALOG.csv": ["Tree"]},
            "packs": {},
        }
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(curated, "MANIFEST", manifest),
            patch.object(
                curated, "get", side_effect=[b"https://example.org", block]
            ) as fetch,
        ):
            kit = Path(tmp)
            curated.install(kit, "test")
            self.assertIn(f"10-{9 + len(block)}", fetch.call_args.args)
            self.assertFalse((kit / "full.zip").exists())
            curated.install(kit, "test")
            self.assertEqual(fetch.call_count, 2)
            page = (kit / "gallery.html").read_text()
            self.assertIn("Tree", page)
            self.assertNotIn("Rock", page)

    def test_corrupt_block_is_not_installed(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(curated, "MANIFEST", {"blocks": [[1, 2, "bad"]]}),
            patch.object(curated, "get", side_effect=[b"https://example.org", b"x"]),
        ):
            with self.assertRaisesRegex(ValueError, "Invalid LihFolk range"):
                curated.lihfolk(Path(tmp), "test")
            self.assertFalse((Path(tmp) / "assets").exists())

    def test_default_counts(self):
        manifest = curated.MANIFEST
        self.assertEqual(len(manifest["packs"]), 8)
        self.assertEqual(len(manifest["selection"]["Models/Kits/CATALOG.csv"]), 106)
        self.assertEqual(len(manifest["selection"]["Materials/CATALOG.csv"]), 101)
