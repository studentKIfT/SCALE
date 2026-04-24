import unittest
from src.validation.ValidationReport import ValidationReport


class TestValidationReport(unittest.TestCase):

    def test_no_errors(self):
        report = ValidationReport(0, "All good\nNo issues\n")
        report.extract_errors_and_warnings()

        self.assertIsNone(report.errors_warnings_text)
        self.assertEqual(report.process_return_code, 0)

    def test_collects_errors_and_warnings(self):
        log = "\n".join([
            "Error: bad",
            "Warning: minor",
            "warning: lowercase",
            "Simulation interrupted"
        ])

        report = ValidationReport(0, log)
        report.extract_errors_and_warnings()

        self.assertEqual(
            report.errors_warnings_text,
            "Error: bad\nWarning: minor\nwarning: lowercase\nSimulation interrupted"
        )
        self.assertEqual(report.process_return_code, 1)

    def test_deduplicates_lines(self):
        log = "\n".join([
            "Warning: dup",
            "Warning: dup",
            " Warning: dup  ",
            "Warning: unique"
        ])

        report = ValidationReport(0, log)
        report.extract_errors_and_warnings()

        self.assertEqual(
            report.errors_warnings_text,
            "Warning: dup\nWarning: unique"
        )
        self.assertEqual(report.process_return_code, 1)