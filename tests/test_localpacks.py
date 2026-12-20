import tempfile
import unittest
from pathlib import Path
import localpacks


class PackTests(unittest.TestCase):
    def test_windows_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            kit = Path(tmp)
            src = kit / "download"
            src.mkdir()
            name = "lihfolk-stud-voxel"
            for file in ("SKILL.md", *localpacks.PACKS[name], "references/"):
                (src / (name + "/" + file).replace("/", "\\")).touch()
            bad = src / (name + "\\..\\escape")
            bad.touch()
            with self.assertRaises(ValueError):
                localpacks.install(kit, src)
            bad.unlink()
            dest = localpacks.install(kit, src)
            self.assertTrue((dest / "scripts/studlib.py").is_file())
            with self.assertRaises(ValueError):
                localpacks.install(kit, src)

    def test_blender_routes_and_review(self):
        import contextlib
        import io
        import review
        import workflow

        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as tmp, contextlib.chdir(tmp):
            kit = Path.cwd()
            vault = kit / "vault"
            Path(".robloxset.json").write_text("{}")
            review.LOG.parent.mkdir(parents=True)
            for key, name in (("map-builder", "roblox-map-builder"), ("stud-voxel", "lihfolk-stud-voxel")):
                self.assertEqual(workflow.pack_name(key), name)
                topics = workflow.topics()
                note = vault / topics[key][0]
                note.parent.mkdir(parents=True, exist_ok=True)
                note.write_text("Test vault article")
                source = kit / name
                source.mkdir()
                (source / "SKILL.md").write_text(f"---\nname: {name}\n---\nOriginal instructions")
                for file in localpacks.PACKS[name]:
                    path = source / file
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.touch()

                def study():
                    with contextlib.redirect_stdout(io.StringIO()) as out:
                        review.study(["rs-" + key, key], root, vault, topics, kit)
                        review.main([])
                    return out.getvalue()

                self.assertIn("robloxset packs PATH", study())
                dest = localpacks.install(kit, source)
                output = study()
                self.assertEqual(output.count("Original instructions"), 1)
                self.assertIn("Test vault article", output)
                self.assertIn(f"rs-{key} skill ✓ pack ✓ vault ✓", output)
                (dest / localpacks.PACKS[name][0]).unlink()
                self.assertIn(f"rs-{key} skill ✓ pack — vault ✓", study())
