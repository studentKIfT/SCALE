import sys
import types
import unittest
from unittest.mock import patch, MagicMock
from pathlib import Path

# ---- Fake dotenv (in case something imports it) ----
dotenv_mod = types.ModuleType("dotenv")
dotenv_mod.load_dotenv = lambda *a, **k: None
sys.modules["dotenv"] = dotenv_mod

# ---- Fake SpiceOutput import path to avoid importing real llm_services ----
# ValidationControl does: from src.llm_services.generation_llm.dtos import SpiceOutput
dtos_mod = types.ModuleType("src.llm_services.generation_llm.dtos")


class SpiceOutput:
    def __init__(self, netlist):
        self.netlist = netlist


dtos_mod.SpiceOutput = SpiceOutput

sys.modules.setdefault("src.llm_services", types.ModuleType("src.llm_services"))
sys.modules.setdefault("src.llm_services.generation_llm", types.ModuleType("src.llm_services.generation_llm"))
sys.modules["src.llm_services.generation_llm.dtos"] = dtos_mod

# ---- Now safe to import validation stuff ----
from src.validation.NgSpiceProcessAdapter import NgSpiceProcessAdapter
from src.validation.ValidationReport import ValidationReport


class TestNgSpiceProcessAdapter(unittest.TestCase):

    @patch("src.validation.NgSpiceProcessAdapter.subprocess.run")
    def test_combines_stdout_and_stderr(self, mock_run):
        mock_run.return_value = MagicMock(
            returncode=0,
            stdout="OUT",
            stderr="ERR",
        )

        adapter = NgSpiceProcessAdapter()
        report = adapter.run_validation(Path("dummy.cir"))

        self.assertIsInstance(report, ValidationReport)
        self.assertEqual(report.process_return_code, 0)
        self.assertEqual(report.log_text, "OUT\nERR")

        mock_run.assert_called_once()

    @patch("src.validation.NgSpiceProcessAdapter.subprocess.run")
    def test_only_stdout(self, mock_run):
        mock_run.return_value = MagicMock(
            returncode=5,
            stdout="OUT",
            stderr="",
        )

        adapter = NgSpiceProcessAdapter()
        report = adapter.run_validation(Path("dummy.cir"))

        self.assertEqual(report.log_text, "OUT")
        self.assertEqual(report.process_return_code, 5)

    @patch("src.validation.NgSpiceProcessAdapter.subprocess.run")
    def test_only_stderr(self, mock_run):
        mock_run.return_value = MagicMock(
            returncode=7,
            stdout="",
            stderr="ERR",
        )

        adapter = NgSpiceProcessAdapter()
        report = adapter.run_validation(Path("dummy.cir"))

        self.assertEqual(report.log_text, "ERR")
        self.assertEqual(report.process_return_code, 7)


if __name__ == "__main__":
    unittest.main()
