from abc import ABC, abstractmethod
from pathlib import Path

from src.validation.ValidationReport import ValidationReport


class NgSpiceInterface(ABC):

    @abstractmethod
    def run_validation(self, netlist_path: Path) -> ValidationReport :
        pass
