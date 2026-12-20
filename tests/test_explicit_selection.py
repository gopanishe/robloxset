import contextlib
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import review
import selection


class SelectionTests(unittest.TestCase):
    def test_study_only_requested_keys_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            topics = {}
            for key in ("world", "shop"):
                folder = root / "skills" / ("rs-" + key)
                folder.mkdir(parents=True)
                (folder / "SKILL.md").write_text(key)
                (root / key).write_text(key)
                topics[key] = (key,)
            with patch.object(review, "record") as record, contextlib.redirect_stdout(io.StringIO()):
                review.study(["shop", "rs-world", "rs-shop"], root, root, topics)
            self.assertEqual([call.args for call in record.call_args_list], [
                ("skill", "shop"), ("vault", "shop"),
                ("skill", "world"), ("vault", "world"),
            ])

    def test_all_preview_matches_selectable(self):
        rows = [("Models", str(i), {"preview": f"{i}.png", "score": i}) for i in range(10)]
        with patch.object(selection.catalog, "query", return_value=rows), contextlib.redirect_stdout(io.StringIO()):
            found = selection.shortlist(Path(__file__), ["stone"])
        self.assertEqual(found["stone"], [str(i) for i in range(10)])
        self.assertEqual(selection.select(found, ["0"], None)["models"], ["0"])

    def test_exact_name_only(self):
        import catalog
        rows = [("Models", "Oak", {"score": 1}), ("Models", "Oak2", {"score": 100})]
        with patch.object(catalog, "query", return_value=rows):
            self.assertEqual(catalog.exact(None, "Models", "oak"), rows[0][1:])
            with self.assertRaisesRegex(ValueError, "Oak, Oak2"):
                catalog.exact(None, "Models", "O")
            rows.append(rows[0])
            with self.assertRaises(ValueError):
                catalog.exact(None, "Models", "Oak")

    def test_vfx_recipe(self):
        import library
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            texture = root / "VFX/Textures/dust.png"
            texture.parent.mkdir(parents=True)
            texture.touch()
            spec = dict(rate=6, lifetime=1.5, size=1, speed=[0, 3],
                        color=[8, 12, 72], grid=1, spread=50, light=0.2)
            files = {}
            row = {"recipe": {"dust": spec}}
            data = library.prepare("vfx", row, root, 64, files)
            self.assertEqual(data["emitters"]["dust"], spec)
            self.assertEqual(files, {"dust": texture.resolve()})
            for bad in ({"rate": -1}, {"speed": [8, 1]}, {"grid": 5}, {"color": [0, 256, 1]}):
                with self.assertRaises(ValueError):
                    library.emitters({"dust": dict(spec, **bad)})
            with self.assertRaises(ValueError):
                library.emitters({"../dust": spec})
