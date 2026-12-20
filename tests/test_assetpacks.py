import tempfile
import unittest
import zipfile
from pathlib import Path

import assetpacks
import catalog


class PackTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.kit = self.root / "kit"
        self.folder = self.kit / "assets"

    def test_folder_then_zip_refresh(self):
        src = self.root / "My UI"
        src.mkdir()
        (src / "Star & Moon.png").write_bytes(b"test")
        assetpacks.install(self.kit, src)
        db = catalog.index(self.folder, "v")
        label, row = catalog.exact(db, "UI", "my-ui--star-moon")
        self.assertEqual(Path(row["path"]).read_bytes(), b"test")
        archive = self.root / "sounds.zip"
        with zipfile.ZipFile(archive, "w") as z:
            z.writestr("a/click.ogg", b"one")
            z.writestr("b/click.ogg", b"two")
        assetpacks.install(self.kit, archive)
        catalog.index(self.folder, "v")
        hits = list(catalog.query(db, ["click"], -1))
        self.assertEqual(len({h[1] for h in hits}), 2)
        catalog.gallery(self.folder, db)
        html = (self.kit / "gallery.html").read_text()
        self.assertIn(label, html)
        self.assertEqual(html.count("<audio"), 2)
        self.assertIn("star &amp; moon", html)

    def test_archive_traversal(self):
        archive = self.root / "bad.zip"
        with zipfile.ZipFile(archive, "w") as z:
            z.writestr("../index.json", b"x")
        with self.assertRaises(ValueError):
            assetpacks.install(self.kit, archive)
        self.assertFalse((self.kit / "AssetPacks" / "bad").exists())

    def test_transform(self):
        self.assertEqual(
            assetpacks.transform(
                {"scale": [2, 1, 1], "translation": [1, 2, 3]}, (1, 1, 1)
            ),
            (3, 3, 4),
        )
