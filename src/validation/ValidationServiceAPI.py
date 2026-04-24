from abc import ABC, abstractmethod

from src.validation.ValidationReport import ValidationReport


class ValidationServiceAPI(ABC):
    @abstractmethod
    def check_integrity(self, spice) -> ValidationReport:
        pass
    