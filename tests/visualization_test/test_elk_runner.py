import unittest
from unittest.mock import patch
import json

from src.visualization.ELK.ELKRunner import run_elk_layout, ElkError


class DummyProc:
    def __init__(self, returncode=0, stdout="", stderr=""):
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr


class TestElkRunner(unittest.TestCase):
    @patch("src.visualization.ELK.ELKRunner.subprocess.run")
    def test_success_parses_json(self, mrun):
        out = {"children": [], "edges": []}
        mrun.return_value = DummyProc(0, stdout=json.dumps(out), stderr="")
        got = run_elk_layout({"id": "root"}, elk_script_path="ELK/elk_layout.js", cwd="src/visualization")
        self.assertEqual(got, out)

    @patch("src.visualization.ELK.ELKRunner.subprocess.run")
    def test_nonzero_returncode_raises(self, mrun):
        mrun.return_value = DummyProc(1, stdout="{}", stderr="boom")
        with self.assertRaises(ElkError):
            run_elk_layout({"id": "root"})

    @patch("src.visualization.ELK.ELKRunner.subprocess.run")
    def test_invalid_json_raises(self, mrun):
        mrun.return_value = DummyProc(0, stdout="{not json}", stderr="warn")
        with self.assertRaises(ElkError):
            run_elk_layout({"id": "root"})


if __name__ == "__main__":
    unittest.main()
