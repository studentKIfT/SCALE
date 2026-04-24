from __future__ import annotations
from pathlib import Path
import subprocess

from src.validation.NgSpiceInterface import NgSpiceInterface
from src.validation.ValidationReport import ValidationReport


class NgSpiceProcessAdapter(NgSpiceInterface):
    def run_validation(self, netlist_path: Path) -> ValidationReport:
        process = subprocess.run(
            ["ngspice_con", "-b", str(netlist_path)],
            capture_output=True,
            text=True
        )

        log_text = "\n".join(
            part for part in [process.stdout, process.stderr] if part
        )

        return ValidationReport(process.returncode, log_text)
