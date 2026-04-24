from __future__ import annotations

import os
from typing import Optional
import requests
from .mock_provider import searchKey
from ..llm_provider import ILLMProvider


class ClaudeProvider(ILLMProvider):
    def __init__(
        self,
        api_key: Optional[str] = None,
        api_base: str = "https://api.anthropic.com",
        anthropic_version: str = "2023-06-01",
    ) -> None:
        self._key = api_key or searchKey('anthropic')
        if not self._key:
            raise RuntimeError("ANTHROPIC_API_KEY is not set")
        self._api_base = api_base.rstrip("/")
        self._version = anthropic_version

    def generate_text(
        self,
        *,
        model: str,
        instructions: str,
        user_input: str,
        temperature: float = 0.0,
        max_output_tokens: int = 800,
    ) -> str:
        url = f"{self._api_base}/v1/messages"
        headers = {
            "content-type": "application/json",
            "x-api-key": self._key,
            "anthropic-version": self._version,
        }

        payload = {
            "model": model,
            "max_tokens": max_output_tokens,
            "temperature": temperature,
            "system": instructions,
            "messages": [{"role": "user", "content": user_input}],
        }

        r = requests.post(url, headers=headers, json=payload, timeout=60)
        r.raise_for_status()
        data = r.json()

        blocks = data.get("content") or []
        out = []
        for b in blocks:
            if isinstance(b, dict) and b.get("type") == "text":
                out.append(b.get("text", ""))
        return "".join(out).strip()