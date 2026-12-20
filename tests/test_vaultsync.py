from pathlib import Path
import tempfile
import unittest
import vaultsync as v


class VaultTests(unittest.TestCase):
    def setUp(self):
        self.kit = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.vault = self.kit / "lih" / v.NAME

    def test_install_refreshes_portal(self):
        import runpy
        from unittest.mock import patch

        root = Path(__file__).resolve().parents[1]
        cli = runpy.run_path(str(root / "robloxset"))
        with (
            patch.dict(cli["install"].__globals__, KIT=self.kit, VAULT=self.vault,
                       binaries=lambda: None),
            patch.object(v, "update"),
            patch.object(v, "sources"),
            patch("builtins.print"),
        ):
            cli["install"](lite=True)
        portal = self.vault / "Robloxset"
        self.assertTrue((portal / "Старт.md").is_file())
        self.assertTrue((portal / "Навыки/rs-assets.md").is_file())

    def test_upstream(self):
        entries = [
            (Path(key), b"old")
            for key in ["same.md", "changed.md", ".obsidian/graph.json", "deleted.md"]
        ]
        old, _ = v.merge(self.vault, self.kit, entries, {})
        (self.vault / "changed.md").write_bytes(b"mine")
        (self.vault / "deleted.md").unlink()
        v.write(self.vault / "Robloxset/Game.md", b"game")
        _, conflicts = v.merge(
            self.vault, self.kit, [(key, b"new") for key, _ in entries], old
        )
        self.assertEqual((self.vault / "same.md").read_bytes(), b"new")
        self.assertEqual((self.vault / "changed.md").read_bytes(), b"mine")
        self.assertFalse((self.vault / "deleted.md").exists())
        self.assertEqual((self.vault / "Robloxset/Game.md").read_bytes(), b"game")
        self.assertEqual(set(conflicts), {"changed.md", ".obsidian/graph.json"})
        self.assertEqual(
            next((self.kit / "incoming").rglob("changed.md")).read_bytes(), b"new"
        )

    def test_pinned_sources_without_checkout(self):
        import subprocess

        repo = self.kit / "lih"
        subprocess.run(["git", "init", "-q", repo], check=True)
        git = ["git", "-C", repo]
        source = repo / "skills/demo/SKILL.md"
        v.write(source, b"original")
        subprocess.run([*git, "add", "skills"], check=True)
        subprocess.run(
            [
                *git,
                "-c",
                "user.name=test",
                "-c",
                "user.email=test@example.com",
                "commit",
                "-qm",
                "test",
            ],
            check=True,
        )
        rev = subprocess.check_output([*git, "rev-parse", "HEAD"], text=True).strip()
        self.assertEqual(v.sources(self.kit, rev), repo / "skills")
        source.write_bytes(b"edited")
        cache = v.sources(self.kit, rev, install=True)
        self.assertEqual((cache / "demo/SKILL.md").read_bytes(), b"original")
        self.assertEqual(source.read_bytes(), b"edited")

    def test_move(self):
        game = self.kit / "Old"
        doc = game / "docs/roblox"
        v.write(doc / "Project Hub.md", b"[model](Map.rbxmx)")
        self.assertTrue(list(v.broken_links(game)))
        v.write(doc / "Map.rbxmx", b"model")
        moved = game.rename(self.kit / "New")
        self.assertFalse(list(v.broken_links(moved)))

    def test_portal_keeps_legacy_notes_untouched(self):
        base = self.vault / v.HOME / "Проекты"
        root = Path(__file__).resolve().parents[1]
        v.portal(self.vault, root)
        self.assertFalse(base.exists())
        for key in ("map-builder", "stud-voxel"):
            self.assertTrue((base.parent / "Навыки" / f"rs-{key}.md").is_file())
        note = base / "Game/docs/roblox/Project Hub.md"
        v.write(note, b"legacy")
        v.portal(self.vault, root)
        self.assertEqual(note.read_bytes(), b"legacy")
        self.assertFalse((base / "Индекс.md").exists())
