from __future__ import annotations


class ValidationReport:
    def __init__(self, process_return_code: int, log_text: str) -> None:
        self.process_return_code = process_return_code
        self.log_text = log_text
        self.errors_warnings_text: str | None = None

    def extract_errors_and_warnings(self) -> None:
        seen: set[str] = set()
        unique_lines: list[str] = []

        for line in self.log_text.splitlines():
            stripped = line.strip()
            if not stripped:
                continue

            if (
                stripped.startswith("Error:")
                or stripped.startswith("Warning:")
                or stripped.startswith("warning")
                or "Simulation interrupted" in stripped
            ):
                if stripped not in seen:
                    seen.add(stripped)
                    unique_lines.append(stripped)

        if unique_lines:
            self.errors_warnings_text = "\n".join(unique_lines)
            self.process_return_code = 1
        else:
            self.errors_warnings_text = None
