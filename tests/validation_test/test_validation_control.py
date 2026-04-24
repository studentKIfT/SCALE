import unittest
from unittest.mock import patch
from pathlib import Path
import tempfile

import sys, types

# fake dotenv
dotenv_mod = types.ModuleType("dotenv")
dotenv_mod.load_dotenv = lambda *a, **k: None
sys.modules["dotenv"] = dotenv_mod

# fake SpiceOutput import path
dtos_mod = types.ModuleType("src.llm_services.generation_llm.dtos")


class SpiceOutput:
    def __init__(self, netlist): self.netlist = netlist


dtos_mod.SpiceOutput = SpiceOutput


sys.modules.setdefault("src.llm_services", types.ModuleType("src.llm_services"))
sys.modules.setdefault("src.llm_services.generation_llm", types.ModuleType("src.llm_services.generation_llm"))
sys.modules["src.llm_services.generation_llm.dtos"] = dtos_mod
from src.validation.ValidationControl import ValidationControl
from src.validation.ValidationReport import ValidationReport


class TestValidationControlEnsureOp(unittest.TestCase):

    def test_inserts_op_before_end(self):
        netlist = ["R1 a b 1k", ".end"]
        result = ValidationControl._ensure_op_before_end(netlist)

        self.assertEqual(result, ["R1 a b 1k", ".op", ".end"])

    def test_does_not_duplicate_op(self):
        netlist = ["R1 a b 1k", ".op", ".end"]
        result = ValidationControl._ensure_op_before_end(netlist)

        self.assertEqual(result, ["R1 a b 1k", ".op", ".end"])

    def test_raises_if_no_end(self):
        with self.assertRaises(ValueError):
            ValidationControl._ensure_op_before_end(["R1 a b 1k"])


class TestValidationControlCheckIntegrity(unittest.TestCase):

    @patch("src.validation.ValidationControl.NgSpiceProcessAdapter.run_validation")
    @patch("src.validation.ValidationControl.ReferenceFile.create_file")
    def test_check_integrity_calls_ngspice_and_extract(
        self, mock_create_file, mock_run_validation
    ):
        fake_path = Path(tempfile.gettempdir()) / "dummy.cir"
        mock_create_file.return_value = fake_path

        mock_run_validation.return_value = ValidationReport(
            0,
            "Warning: problem"
        )

        spice = type("SpiceStub", (), {"netlist": ["R1 a b 1k", ".end"]})()

        vc = ValidationControl()
        report = vc.check_integrity(spice)

        mock_create_file.assert_called_once()
        mock_run_validation.assert_called_once_with(fake_path)

        self.assertEqual(report.process_return_code, 1)
        self.assertEqual(report.errors_warnings_text, "Warning: problem")

    @patch("src.validation.ValidationControl.NgSpiceProcessAdapter.run_validation")
    @patch("src.validation.ValidationControl.ReferenceFile.create_file")
    def test_missing_end_raises(self, mock_create_file, mock_run_validation):
        spice = type("SpiceStub", (), {"netlist": ["R1 a b 1k"]})()

        vc = ValidationControl()

        with self.assertRaises(ValueError):
            vc.check_integrity(spice)

        mock_create_file.assert_not_called()
        mock_run_validation.assert_not_called()
