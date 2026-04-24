
from __future__ import annotations

from typing import Any, Dict, List

import pytest

from src.llm_services.generation_llm.providers.openai_provider import OpenAIProvider
from src.llm_services.generation_llm.providers.perplexity_provider import PerplexityProvider
from src.llm_services.generation_llm.providers.gemini_provider import GeminiProvider
from src.llm_services.generation_llm.providers.claude_provider import ClaudeProvider
from src.llm_services.generation_llm.providers.ollama_provider import OllamaProvider


def test_openai_provider_calls_responses_api_and_returns_output_text(monkeypatch: pytest.MonkeyPatch) -> None:
    p = OpenAIProvider(api_key="unit-test-key")

    out = p.generate_text(
        model="gpt-test",
        instructions="SYSTEM",
        user_input='{"spiceCode":["* ok",".end"]}',
        temperature=0.2,
        max_output_tokens=10,
    )

    assert out == '{"spiceCode":["* ok",".end"]}'

    # Our dummy OpenAI client stores the last kwargs for verification.
    last = p._client.responses.last_kwargs  # type: ignore[attr-defined]
    assert last is not None
    assert last["model"] == "gpt-test"
    assert last["instructions"] == "SYSTEM"
    assert last["input"].startswith("{")
    assert last["temperature"] == 0.2
    assert last["max_output_tokens"] == 10


def test_perplexity_provider_uses_chat_completions(monkeypatch: pytest.MonkeyPatch) -> None:
    p = PerplexityProvider(api_key="unit-test-key", base_url="https://api.perplexity.ai")

    out = p.generate_text(
        model="sonar",
        instructions="SYSTEM",
        user_input="USER",
        temperature=0.0,
        max_output_tokens=55,
    )

    assert out.startswith("{") and out.endswith("}")  # dummy response is JSON-like
    last = p._client.chat.completions.last_kwargs  # type: ignore[attr-defined]
    assert last is not None
    assert last["model"] == "sonar"
    assert last["temperature"] == 0.0
    assert last["max_tokens"] == 55
    assert last["messages"][0]["role"] == "system"
    assert last["messages"][1]["role"] == "user"


class _Resp:
    def __init__(self, payload: Dict[str, Any]) -> None:
        self._payload = payload

    def raise_for_status(self) -> None:
        return None

    def json(self) -> Dict[str, Any]:
        return self._payload


def test_gemini_provider_parses_candidates_text(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: Dict[str, Any] = {}

    def fake_post(url: str, headers: Dict[str, str], json: Dict[str, Any], timeout: int):
        calls["url"] = url
        calls["headers"] = headers
        calls["payload"] = json
        return _Resp(
            {
                "candidates": [
                    {"content": {"parts": [{"text": "  hello "}, {"text": "world"}]}}
                ]
            }
        )

    monkeypatch.setattr("requests.post", fake_post)

    p = GeminiProvider(api_key="unit-test-key", api_base="https://generativelanguage.googleapis.com/")
    out = p.generate_text(
        model="gemini-test",
        instructions="SYSTEM",
        user_input="USER",
        temperature=0.7,
        max_output_tokens=123,
    )

    assert out == "hello world"
    assert calls["url"].endswith("/v1beta/models/gemini-test:generateContent")
    assert calls["headers"]["x-goog-api-key"] == "unit-test-key"
    assert calls["payload"]["generationConfig"]["maxOutputTokens"] == 123


def test_gemini_provider_returns_empty_on_no_candidates(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_post(url: str, headers: Dict[str, str], json: Dict[str, Any], timeout: int):
        return _Resp({"candidates": []})

    monkeypatch.setattr("requests.post", fake_post)

    p = GeminiProvider(api_key="unit-test-key")
    assert p.generate_text(model="m", instructions="i", user_input="u", temperature=0, max_output_tokens=1) == ""


def test_claude_provider_parses_text_blocks(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: Dict[str, Any] = {}

    def fake_post(url: str, headers: Dict[str, str], json: Dict[str, Any], timeout: int):
        calls["url"] = url
        calls["headers"] = headers
        calls["payload"] = json
        return _Resp(
            {
                "content": [
                    {"type": "text", "text": "Hello "},
                    {"type": "text", "text": "Claude"},
                    {"type": "not_text", "text": "ignored"},
                ]
            }
        )

    monkeypatch.setattr("requests.post", fake_post)

    p = ClaudeProvider(api_key="unit-test-key", api_base="https://api.anthropic.com", anthropic_version="2023-06-01")
    out = p.generate_text(model="claude-test", instructions="SYS", user_input="USER", temperature=0.1, max_output_tokens=5)

    assert out == "Hello Claude"
    assert calls["url"].endswith("/v1/messages")
    assert calls["headers"]["x-api-key"] == "unit-test-key"
    assert calls["payload"]["model"] == "claude-test"


def test_ollama_provider_generate_and_list_models(monkeypatch: pytest.MonkeyPatch) -> None:
    gen_calls: Dict[str, Any] = {}
    tags_calls: Dict[str, Any] = {}

    def fake_post(url: str, json: Dict[str, Any], timeout: int):
        gen_calls["url"] = url
        gen_calls["payload"] = json
        return _Resp({"response": "  OK  "})

    def fake_get(url: str, timeout: int):
        tags_calls["url"] = url
        return _Resp({"models": [{"name": "qwen2.5-coder:7b"}, {"name": ""}, {"no": "name"}]})

    monkeypatch.setattr("requests.post", fake_post)
    monkeypatch.setattr("requests.get", fake_get)

    p = OllamaProvider(base_url="http://localhost:11434/")
    out = p.generate_text(model="m", instructions="SYS", user_input="USER", temperature=0.2, max_output_tokens=11)

    assert out == "OK"
    assert gen_calls["url"].endswith("/api/generate")
    assert "SYS" in gen_calls["payload"]["prompt"]
    assert "USER" in gen_calls["payload"]["prompt"]
    assert gen_calls["payload"]["options"]["num_predict"] == 11

    models = p.list_models()
    assert models == ["qwen2.5-coder:7b"]
    assert tags_calls["url"].endswith("/api/tags")
