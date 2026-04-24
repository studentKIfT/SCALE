from __future__ import annotations

import os
from typing import Any, Dict, Optional

import requests

from ..llm_provider import ILLMProvider


class OllamaProvider(ILLMProvider):
    """
    Local Ollama provider. Uses http://localhost:11434 by default.
    Env override: OLLAMA_BASE_URL
    """

    def __init__(self, base_url: Optional[str] = None) -> None:
        self._base_url = (base_url or os.getenv("OLLAMA_BASE_URL") or "http://localhost:11434").rstrip("/")

    def generate_text(
        self,
        *,
        model: str,
        instructions: str,
        user_input: str,
        temperature: float,
        max_output_tokens: int,
    ) -> str:
        prompt = f"{instructions}\n\n{user_input}".strip()

        payload: Dict[str, Any] = {
            "model": model,           # e.g. "qwen2.5-coder:7b"
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": float(temperature),
                "num_predict": int(max_output_tokens),
            },
        }

        r = requests.post(f"{self._base_url}/api/generate", json=payload, timeout=120)
        r.raise_for_status()
        data = r.json()
        return (data.get("response") or "").strip()

    def list_models(self) -> list[str]:
        """Return locally installed model names (what user can pick)."""
        r = requests.get(f"{self._base_url}/api/tags", timeout=10)
        r.raise_for_status()
        data = r.json()
        return [
            m["name"].removesuffix(":latest")
            for m in data.get("models", [])
            if isinstance(m, dict) and m.get("name")
        ]