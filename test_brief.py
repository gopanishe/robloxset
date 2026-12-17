import unittest
import brief


class BriefTests(unittest.TestCase):
    def test_one_sequence(self):
        self.assertEqual(
            brief.choose("Магазин с кнопкой покупки и сохранением"),
            ["economy", "network", "data", "ui"],
        )

    def test_scene_reward(self):
        self.assertEqual(
            brief.choose("Лесной плейс с наградой"), ["world", "economy", "network"]
        )

    def test_override(self):
        self.assertEqual(brief.choose("shop", ["world", "world"]), ["world"])
