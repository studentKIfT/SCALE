
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Optional

import pytest

from src.llm_services.generation_llm.dtos import LLMConfig
from src.llm_services.generation_llm.generation_service import GenerationService


@dataclass
class SpyProvider:
    """A minimal provider used to verify call arguments (offline)."""
    last_kwargs: Optional[Dict[str, Any]] = None
    response_text: str = '{"spiceCode":["* spy","R1 N1 0 1k"]}'

    def generate_text(self, **kwargs: Any) -> str:
        self.last_kwargs = dict(kwargs)
        return self.response_text


def test_generate_spice_uses_injected_provider_and_adds_metadata() -> None:
    cfg = LLMConfig(provider="mock", model="ignored", temperature=0.3, max_output_tokens=321)
    spy = SpyProvider()

    svc = GenerationService(config=cfg, provider=spy)  # injected provider is cached under cfg.provider
    out = svc.generate_spice(task="Make a resistor", context=["Use 1k"])

    assert out.netlist[-1] == ".end"
    assert out.metadata["provider"] == "mock"
    assert isinstance(out.metadata["model"], str)

    # Verify provider call contract
    assert spy.last_kwargs is not None
    assert spy.last_kwargs["temperature"] == 0.3
    assert spy.last_kwargs["max_output_tokens"] == 321
    assert "instructions" in spy.last_kwargs and "user_input" in spy.last_kwargs
    assert "Relevant context" in spy.last_kwargs["user_input"]


def test_select_llm_changes_provider_and_model() -> None:
    svc = GenerationService(config=LLMConfig(provider="mock"))
    svc.select_llm(provider="ollama", model="qwen2.5-coder:7b")

    # We avoid creating a real Ollama provider here. Instead, ensure config was updated.
    # The provider will be instantiated lazily on the first generate call.
    assert svc._config.provider == "ollama"  # type: ignore[attr-defined]
    assert svc._config.model == "qwen2.5-coder:7b"  # type: ignore[attr-defined]


def test_unknown_provider_raises_value_error() -> None:
    svc = GenerationService(config=LLMConfig(provider="unknown_provider"))
    with pytest.raises(ValueError):
        svc.generate_spice(task="test", provider_override="definitely_unknown")


def test_provider_is_cached_by_name(monkeypatch: pytest.MonkeyPatch) -> None:
    svc = GenerationService(config=LLMConfig(provider="mock"))
    build_calls = {"count": 0}

    def _fake_build(name: str):
        build_calls["count"] += 1
        return SpyProvider()

    monkeypatch.setattr(svc, "_build_provider", _fake_build)

    # First call -> build once
    svc.generate_spice(task="t1", provider_override="mock")
    # Second call with same provider -> reuse cached provider, no new build
    svc.generate_spice(task="t2", provider_override="mock")

    assert build_calls["count"] == 1
