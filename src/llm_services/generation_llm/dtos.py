from __future__ import annotations
from dataclasses import dataclass
from typing import List, Dict, Any


@dataclass
class LLMConfig:
    provider: str = "openai"
    model: str = "gpt-4.1-mini"
    temperature: float = 0.2
    max_output_tokens: int = 1200


@dataclass
class SpiceOutput:
    netlist: List[str]
    raw_text: str
    metadata: Dict[str, Any]
