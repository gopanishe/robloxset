"""Offline asset integrity and cross-platform selection tests."""

import json
import runpy
import unittest
from pathlib import Path
from unittest.mock import patch
import catalog
import library

ROOT = Path(__file__).resolve().parent
cli = runpy.run_path(str(ROOT / "robloxset"))
folder = cli["ASSETS"]


class SetupTests(unittest.TestCase):
    def test_platform_manifests(self):
        manifest = json.loads((ROOT / "toolchains.json").read_text())
        for key in ["windows-x86_64", "macos-aarch64", "macos-x86_64", "linux-x86_64"]:
            self.assertEqual(
                set(manifest[key]), {"rojo", "selene", "stylua", "luau-lsp"}
            )
            for path, sha in manifest[key].values():
                self.assertIn("/releases/download/", path)
                self.assertRegex(sha, r"^[0-9a-f]{64}$")

    def test_windows_suffix(self):
        binary = cli["binary"]
        with patch.dict(binary.__globals__, WIN=True):
            self.assertEqual(binary("rojo").name, "rojo.exe")


@unittest.skipUnless(
    (folder / "INDEX.md").is_file(), "Install the external library first"
)
class ResourceTests(unittest.TestCase):
    def test_catalogue(self):
        db = catalog.index(folder, cli["SHA"])
        counts = dict.fromkeys(library.KINDS, 0)

        def verify(path, size):
            self.assertTrue(path.is_file(), str(path))
            return ""

        with patch.object(library, "image", verify):
            for category, name, row in catalog.query(db, [], -1):
                for kind, expected in library.KINDS.items():
                    if category != expected:
                        continue
                    counts[kind] += 1
                    data = library.prepare(kind, row, folder, 64)
                    if kind == "animation":
                        self.assertEqual(data["nodes"][0][0], "KeyframeSequence")
                        self.assertTrue(any(x[0] == "Pose" for x in data["nodes"]))
                    else:
                        self.assertTrue(data["maps"])
        self.assertEqual(counts, dict(animation=9, material=204, sky=48, vfx=3))


class IntegrationTests(unittest.TestCase):
    def test_vendored_sources(self):
        files = set((ROOT / "references").glob("*/*/source.md"))
        routed = [f for _, refs, _, _ in cli["routes"]().values() for f in refs]
        self.assertEqual(len(files), 62)
        self.assertEqual(len(routed), 51)
        self.assertEqual(len(set(routed)), 51)
        self.assertTrue(set(routed) <= files)

    def test_image_roles(self):
        data = {"maps": {"Back": "SkyBk", "Up": "SkyUp"}}
        with patch.object(library, "upload", side_effect=["123", "456"]):
            library.permanent(
                data, {"SkyBk": "a", "SkyUp": "b"}, None, None, "userId:1"
            )
        self.assertEqual(data["ids"], {"Back": "123", "Up": "456"})
