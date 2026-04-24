from __future__ import annotations
from .mock_provider import searchKey
import os
from typing import Optional
import requests

from ..llm_provider import ILLMProvider


class GeminiProvider(ILLMProvider):
    def __init__(self, api_key: Optional[str] = None, api_base: str = "https://generativelanguage.googleapis.com") -> None:
        self._key = api_key or searchKey('gemini')
        if not self._key:
            raise RuntimeError("GEMINI_API_KEY is not set")
        self._api_base = api_base.rstrip("/")

    def generate_text(
        self,
        *,
        model: str,
        instructions: str,
        user_input: str,
        temperature: float = 0.0,
        max_output_tokens: int = 800,
    ) -> str:
        url = f"{self._api_base}/v1beta/models/{model}:generateContent"
        headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": self._key,
        }

        payload = {
            "system_instruction": {
                "parts": [{"text": instructions}],
            },
            "contents": [
                {"role": "user", "parts": [{"text": user_input}]},
            ],
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": max_output_tokens,
            },
        }

        r = requests.post(url, headers=headers, json=payload, timeout=60)
        r.raise_for_status()
        data = r.json()

        candidates = data.get("candidates") or []
        if not candidates:
            return ""
        content = candidates[0].get("content") or {}
        parts = content.get("parts") or []
        text = "".join(p.get("text", "") for p in parts if isinstance(p, dict))
        return text.strip()