import unittest
from src.validation.ReferenceFile import ReferenceFile


class TestReferenceFile(unittest.TestCase):

    def test_create_file_creates_and_writes(self):
        rf = ReferenceFile("line1\nline2", "t.cir")
        path = rf.create_file()

        self.assertTrue(path.exists())
        self.assertEqual(path.read_text(), "line1\nline2")

        rf.cleanup()

    def test_create_file_is_idempotent(self):
        rf = ReferenceFile("abc", "t.cir")
        p1 = rf.create_file()
        p2 = rf.create_file()

        self.assertEqual(p1, p2)
        rf.cleanup()

    def test_cleanup_resets_state(self):
        rf = ReferenceFile("abc", "t.cir")
        rf.create_file()
        rf.cleanup()

        self.assertIsNone(rf.get_path())

    def test_context_manager_current_behavior(self):
        rf = ReferenceFile("abc", "t.cir")

        with rf as path:
            self.assertIsNone(path)

        self.assertIsNone(rf.get_path())
        