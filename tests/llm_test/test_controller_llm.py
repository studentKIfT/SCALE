
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from src.llm_services.ControllerLLM import ControllerLLM
from src.llm_services.generation_llm.dtos import SpiceOutput


@dataclass
class _Ctx:
    text: str
    doc_id: str
    chunk_index: int
    score: float


class _FakeRag:
    def __init__(self) -> None:
        self.retrieve_calls: List[Dict[str, Any]] = []
        self.ingest_calls: List[Dict[str, Any]] = []
        self.remove_calls: List[Dict[str, Any]] = []
        self.wipe_calls: List[Dict[str, Any]] = []
        self.reindex_calls: List[Dict[str, Any]] = []

    def ingest_document(self, doc_id: str, text: str, user_id: Optional[str] = None, extra_metadata=None) -> int:
        self.ingest_calls.append({"doc_id": doc_id, "text": text, "user_id": user_id, "extra_metadata": extra_metadata})
        return 1

    def remove_document(self, doc_id: str, user_id: Optional[str] = None) -> bool:
        self.remove_calls.append({"doc_id": doc_id, "user_id": user_id})
        return True

    def wipe_all(self, user_id: Optional[str] = None) -> bool:
        self.wipe_calls.append({"user_id": user_id})
        return True

    def synchronize_index(self, user_id: Optional[str] = None) -> int:
        self.reindex_calls.append({"user_id": user_id})
        return 42

    def retrieve_context(self, query: str, k: int, user_id: Optional[str] = None):
        self.retrieve_calls.append({"query": query, "k": k, "user_id": user_id})
        return [
            _Ctx(text="chunk text", doc_id="docA", chunk_index=3, score=0.12),
            _Ctx(text="other", doc_id="docB", chunk_index=1, score=0.34),
        ]


class _FakeGen:
    def __init__(self) -> None:
        self.calls: List[Dict[str, Any]] = []
        self.selected: List[Dict[str, Any]] = []

    def generate_spice(self, *, task: str, context: List[str], model_override=None, provider_override=None) -> SpiceOutput:
        self.calls.append({"task": task, "context": context, "model_override": model_override, "provider_override": provider_override})
        return SpiceOutput(netlist=["* ok", ".end"], raw_text="RAW", metadata={"provider": "mock", "model": "mock"})

    def select_llm(self, *, provider: str, model: Optional[str] = None) -> None:
        self.selected.append({"provider": provider, "model": model})


def test_controller_generate_spice_runs_rag_then_llm_and_attaches_metadata() -> None:
    rag = _FakeRag()
    gen = _FakeGen()
    c = ControllerLLM(rag=rag, gen=gen, default_k=5)

    out = c.generate_spice("Build a divider", user_id="u1")

    assert rag.retrieve_calls[0]["k"] == 5
    assert gen.calls, "LLM generation should be called"
    assert "rag" in out.metadata
    assert out.metadata["rag"]["k"] == 5
    assert len(out.metadata["rag"]["used_chunks"]) == 2

    # Ensure the context formatting includes the doc id and chunk index
    ctx_lines = gen.calls[0]["context"]
    assert ctx_lines[0].startswith("[docA#3")
    assert "chunk text" in ctx_lines[0]


def test_controller_delegates_kb_methods() -> None:
    rag = _FakeRag()
    gen = _FakeGen()
    c = ControllerLLM(rag=rag, gen=gen)

    assert c.ingest_document("d", "t", user_id="u1") == 1
    assert c.remove_document("d", user_id="u1") is True
    assert c.wipe_all(user_id="u1") is True
    assert c.reindex(user_id="u1") == 42


def test_controller_select_llm_delegates() -> None:
    rag = _FakeRag()
    gen = _FakeGen()
    c = ControllerLLM(rag=rag, gen=gen)

    c.select_llm(provider="ollama", model="qwen2.5-coder:7b")
    assert gen.selected == [{"provider": "ollama", "model": "qwen2.5-coder:7b"}]
