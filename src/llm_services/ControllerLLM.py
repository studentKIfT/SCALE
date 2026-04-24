from __future__ import annotations
from typing import Any, Dict, Optional

from .knowledge_rag.knowledge_service import KnowledgeRagService
from .generation_llm.generation_service import GenerationService
from .generation_llm.dtos import SpiceOutput

class ControllerLLM:
    def __init__(self, rag: KnowledgeRagService, gen: GenerationService, default_k: int = 5) -> None:
        self._rag = rag
        self._gen = gen
        self._default_k = default_k

    # KB management
    def ingest_document(self, doc_id: str, text: str, user_id: Optional[str] = None, meta: Optional[Dict[str, Any]] = None) -> int:
        return self._rag.ingest_document(doc_id=doc_id, text=text, user_id=user_id, extra_metadata=meta)

    def remove_document(self, doc_id: str, user_id: Optional[str] = None) -> bool:
        return self._rag.remove_document(doc_id=doc_id, user_id=user_id)

    def wipe_all(self, user_id: Optional[str] = None) -> bool:
        return self._rag.wipe_all(user_id=user_id)

    def reindex(self, user_id: Optional[str] = None) -> int:
        return self._rag.synchronize_index(user_id=user_id)

    # main: RAG -> LLM
    def generate_spice(self, task: str, *, user_id: Optional[str] = None, k: Optional[int] = None, model_override: Optional[str] = None, provider: Optional[str] = None) -> SpiceOutput:
        kk = k or self._default_k
        ctx = self._rag.retrieve_context(query=task, k=kk, user_id=user_id)

        context_lines = [f"[{c.doc_id}#{c.chunk_index} d={c.score:.4f}] {c.text}" for c in ctx]
        out = self._gen.generate_spice(task=task, context=context_lines, model_override=model_override, provider_override=provider)

        out.metadata["rag"] = {
            "k": kk,
            "used_chunks": [
                {"doc_id": c.doc_id, "chunk_index": c.chunk_index, "score": c.score}
                for c in ctx
            ],
        }
        return out
    def clear_provider_cache(self, provider: str) -> None:
        """Evict a cached provider instance so it is rebuilt with the current env key."""
        self._gen.clear_provider(provider)

    def select_llm(self, *, provider: str, model: Optional[str] = None) -> None:
        self._gen.select_llm(provider=provider, model=model)