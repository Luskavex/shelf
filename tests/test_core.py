import os
import tempfile
import unittest
from pathlib import Path

from shelf.core import JOURNAL, Rule, apply, plan, undo


class ShelfTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        for name in ("Invoice.PDF", "photo.jpg", "notes.txt"):
            (self.root / name).write_text(name)
        os.utime(self.root / "Invoice.PDF", (1_700_000_000, 1_700_000_000))  # Nov 2023
        self.rules = [Rule("*.pdf", "Documents/{year}"), Rule("*.jpg", "Pictures/{ext}")]

    def tearDown(self):
        self.tmp.cleanup()

    def test_plan_touches_nothing(self):
        moves = plan(self.root, self.rules)
        self.assertEqual({m.src.name for m in moves}, {"Invoice.PDF", "photo.jpg"})
        self.assertTrue((self.root / "Invoice.PDF").exists())

    def test_templates_and_case_insensitive_match(self):
        dst = {m.src.name: m.dst for m in plan(self.root, self.rules)}
        self.assertEqual(dst["Invoice.PDF"], self.root / "Documents/2023/Invoice.PDF")
        self.assertEqual(dst["photo.jpg"], self.root / "Pictures/jpg/photo.jpg")

    def test_never_overwrites(self):
        (self.root / "Pictures/jpg").mkdir(parents=True)
        (self.root / "Pictures/jpg/photo.jpg").write_text("older")
        moves = plan(self.root, self.rules)
        self.assertEqual([m.status for m in moves if m.src.name == "photo.jpg"], ["conflict"])
        apply(self.root, moves)
        self.assertEqual((self.root / "Pictures/jpg/photo.jpg").read_text(), "older")
        self.assertTrue((self.root / "photo.jpg").exists())

    def test_apply_then_undo_restores_everything(self):
        self.assertEqual(apply(self.root, plan(self.root, self.rules)), 2)
        self.assertFalse((self.root / "photo.jpg").exists())
        self.assertEqual(undo(self.root), 2)
        for name in ("Invoice.PDF", "photo.jpg", "notes.txt"):
            self.assertTrue((self.root / name).exists(), name)
        self.assertFalse((self.root / "Pictures").exists())
        self.assertEqual((self.root / JOURNAL).read_text(), "")

    def test_rule_cannot_escape_root(self):
        with self.assertRaises(ValueError):
            plan(self.root, [Rule("*.txt", "../outside")])


if __name__ == "__main__":
    unittest.main()
