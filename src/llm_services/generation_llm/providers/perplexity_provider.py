from __future__ import annotations
from .mock_provider import searchKey
import os
from typing import Optional

from openai import OpenAI

from ..llm_provider import ILLMProvider


class PerplexityProvider(ILLMProvider):
    def __init__(self, api_key: Optional[str] = None, base_url: str = "https://api.perplexity.ai") -> None:
        key = api_key or searchKey('perplexity')
        if not key:
            raise RuntimeError("PERPLEXITY_API_KEY is not set")
        self._client = OpenAI(api_key=key, base_url=base_url)

    def generate_text(
        self,
        *,
        model: str,
        instructions: str,
        user_input: str,
        temperature: float = 0.0,
        max_output_tokens: int = 800,
    ) -> str:
        resp = self._client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": instructions},
                {"role": "user", "content": user_input},
            ],
            temperature=temperature,
            max_tokens=max_output_tokens,
        )
        text = resp.choices[0].message.content or ""
        return text.strip()