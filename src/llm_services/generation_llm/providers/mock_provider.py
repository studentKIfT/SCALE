from __future__ import annotations
from src.orchestrator.db.session import db_session
from sqlalchemy import select
from src.orchestrator.db.models.models import LlmApiKey
import json

from ..llm_provider import ILLMProvider

def _load_db_keys() -> dict[str, str]:
    """Return {provider: api_key} for all rows in llm_api_key."""
    with db_session() as session:
        rows = session.execute(select(LlmApiKey)).scalars().all()
        return {r.provider: r.api_key for r in rows}


def searchKey(provider: str) -> str | None:
    db_keys = _load_db_keys()
    if db_keys.get(provider):
        return db_keys.get(provider)
    return None


class MockProvider(ILLMProvider):
    def generate_text(
        self,
        *,
        model: str,
        instructions: str,
        user_input: str,
        temperature: float,
        max_output_tokens: int,
    ) -> str:
        return json.dumps(
            {
                "spiceCode": [
                    "V1 N1 0 DC 5",
                    "R1 N1 0 1k",
                    ".end",
                ]
            },
            ensure_ascii=False,
        )
