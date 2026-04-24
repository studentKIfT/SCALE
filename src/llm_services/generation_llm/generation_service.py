from __future__ import annotations
from typing import List, Optional, Dict, Any

from .dtos import LLMConfig, SpiceOutput
from .prompt_builder import PromptBuilder
from .output_parser import SpiceOutputParser
from .llm_provider import ILLMProvider
from .providers import OpenAIProvider
from .providers import MockProvider
from .providers import PerplexityProvider, GeminiProvider, ClaudeProvider, OllamaProvider


_DEFAULT_MODELS: Dict[str, str] = {
    "openai":     "gpt-4.1-mini",
    "perplexity": "sonar",
    "gemini":     "gemini-2.0-flash",
    "claude":     "claude-haiku-4-5-20251001",
    "anthropic":  "claude-haiku-4-5-20251001",
    "ollama":     "qwen2.5-coder:7b",
    "mock":       "mock",
}


class GenerationService:
    def __init__(
        self,
        *,
        config: Optional[LLMConfig] = None,
        provider: Optional[ILLMProvider] = None,
    ) -> None:
        self._config = config or LLMConfig()

        self._providers: Dict[str, ILLMProvider] = {}

        if provider is not None:
            self._providers[self._config.provider] = provider

        self._prompts = PromptBuilder()
        self._parser = SpiceOutputParser()

    def select_llm(self, *, provider: str, model: Optional[str] = None) -> None:
        self._config.provider = provider
        if model is not None:
            self._config.model = model

    def generate_spice(
        self,
        *,
        task: str,
        context: Optional[List[str]] = None,
        model_override: Optional[str] = None,
        provider_override: Optional[str] = None,
    ) -> SpiceOutput:
        cfg = self._config

        provider_name = (provider_override or cfg.provider).lower()
        model = model_override or _DEFAULT_MODELS.get(provider_name, cfg.model)

        provider = self._get_provider(provider_name)

        instructions = self._prompts.build_instructions()
        user_input = self._prompts.build_user_input(task=task, context=context)

        raw = provider.generate_text(
            model=model,
            instructions=instructions,
            user_input=user_input,
            temperature=cfg.temperature,
            max_output_tokens=cfg.max_output_tokens,
        )

        lines = self._parser.parse_spice_lines(raw)
        meta: Dict[str, Any] = {"provider": provider_name, "model": model}

        return SpiceOutput(netlist=lines, raw_text=raw, metadata=meta)

    def _get_provider(self, provider_name: str) -> ILLMProvider:
        if provider_name in self._providers:
            return self._providers[provider_name]

        inst = self._build_provider(provider_name)
        self._providers[provider_name] = inst
        return inst

    def clear_provider(self, provider_name: str) -> None:
        """Remove a cached provider instance so it is rebuilt on next use."""
        self._providers.pop(provider_name, None)

    def _build_provider(self, provider_name: str) -> ILLMProvider:
        if provider_name == "openai":
            return OpenAIProvider()
        if provider_name == "mock":
            return MockProvider()
        if provider_name == "perplexity":
            return PerplexityProvider()
        if provider_name == "gemini":
            return GeminiProvider()
        if provider_name in ("claude", "anthropic"):
            return ClaudeProvider()
        if provider_name == "ollama":
            return OllamaProvider()

        raise ValueError(f"Unknown provider: {provider_name}")