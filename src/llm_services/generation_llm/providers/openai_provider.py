from __future__ import annotations
import os
from .mock_provider import searchKey
from dotenv import load_dotenv
load_dotenv()
from typing import Optional
from ..llm_provider import ILLMProvider


class OpenAIProvider(ILLMProvider):
    def __init__(self, api_key: Optional[str] = None) -> None:
        try:
            from openai import OpenAI
        except Exception as e:
            raise RuntimeError("OpenAI SDK not installed. Run: pip install openai") from e

        key = api_key or searchKey('openai')
        if not key:
            raise RuntimeError("OPENAI_API_KEY is not set")

        self._client = OpenAI(api_key=key)

    def generate_text(
        self,
        *,
        model: str,
        instructions: str,
        user_input: str,
        temperature: float,
        max_output_tokens: int,
    ) -> str:
        resp = self._client.responses.create(
            model=model,
            instructions=instructions,
            input=user_input,
            temperature=temperature,
            max_output_tokens=max_output_tokens,
        )
        out = getattr(resp, "output_text", None)
        if isinstance(out, str) and out.strip():
            return out.strip()

        # fallback
        s = str(resp)
        return s.strip()
