from __future__ import annotations

from src.validation.ReferenceFile import ReferenceFile
from src.validation.NgSpiceInterface import NgSpiceInterface
from src.validation.NgSpiceProcessAdapter import NgSpiceProcessAdapter
from src.validation.ValidationReport import ValidationReport
from src.validation.ValidationServiceAPI import ValidationServiceAPI
from src.llm_services.generation_llm.dtos import SpiceOutput


class ValidationControl(ValidationServiceAPI):

    def __init__(self) -> None:
        self._temp_file: ReferenceFile | None = None

    @staticmethod
    def _ensure_op_before_end(netlist: list[str]) -> list[str]:
        lines = [line.rstrip() for line in netlist]

        end_index: int | None = None
        for i, line in enumerate(lines):
            if line.strip().lower() == ".end":
                end_index = i
                break

        if end_index is None:
            raise ValueError("Netlist must contain '.end'")

        if not any(line.strip().lower() == ".op" for line in lines):
            lines.insert(end_index, ".op")

        return lines

    def check_integrity(self, spice: SpiceOutput) -> ValidationReport:

        normalized_lines = self._ensure_op_before_end(spice.netlist)
        netlist = "\n".join(normalized_lines)

        self._temp_file = ReferenceFile(netlist_text=netlist)
        file_path = self._temp_file.create_file()

        ngspice: NgSpiceInterface = NgSpiceProcessAdapter()
        validation_report = ngspice.run_validation(file_path)
        validation_report.extract_errors_and_warnings()
        return validation_report
