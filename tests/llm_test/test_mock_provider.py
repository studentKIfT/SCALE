
from __future__ import annotations

import json

from src.llm_services.generation_llm.providers.mock_provider import MockProvider


def test_mock_provider_returns_valid_json_spice_code() -> None:
    p = MockProvider()
    raw = p.generate_text(
        model="mock",
        instructions="ignored",
        user_input="ignored",
        temperature=0.0,
        max_output_tokens=10,
    )
    obj = json.loads(raw)
    assert "spiceCode" in obj
    assert obj["spiceCode"][-1].lower() == ".end"
