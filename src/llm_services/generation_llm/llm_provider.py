from __future__ import annotations
from abc import ABC, abstractmethod


class ILLMProvider(ABC):
    @abstractmethod
    def generate_text(
        self,
        *,
        model: str,
        instructions: str,
        user_input: str,
        temperature: float,
        max_output_tokens: int,
    ) -> str:
        raise NotImplementedError()
