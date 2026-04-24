
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

import pytest

from src.llm_services.knowledge_rag.knowledge_service import KnowledgeRagService
from src.llm_services.knowledge_rag.dtos import ContextChunk


@dataclass
class _FakeChunker:
    used_split: int = 0
    used_split_lines: int = 0

    def split(self, text: str) -> List[str]:
        self.used_split += 1
        return ["A", "B"]

    def split_lines(self, text: str, *, lines_per_chunk: int = 80, overlap_lines: int = 15) -> List[str]:
        self.used_split_lines += 1
        return ["L1", "L2", "L3"]


class _FakeEmbedder:
    def __init__(self) -> None:
        self.embed_texts_calls: List[List[str]] = []
        self.embed_query_calls: List[str] = []

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        self.embed_texts_calls.append(list(texts))
        return [[float(i), 0.0, 1.0] for i in range(len(texts))]

    def embed_query(self, query: str) -> List[float]:
        self.embed_query_calls.append(query)
        return [1.0, 0.0, 1.0]


class _FakeDB:
    def __init__(self) -> None:
        self.upserts: List[Dict[str, Any]] = []
        self.queries: List[Dict[str, Any]] = []
        self.deleted_docs: List[str] = []
        self.deleted_where: List[Dict[str, Any]] = []
        self.wiped: int = 0
        self.dump_payload: Tuple[List[str], List[str], List[Dict[str, Any]]] = ([], [], [])

    def upsert_chunks(self, ids, documents, embeddings, metadatas) -> None:
        self.upserts.append(
            {"ids": ids, "documents": documents, "embeddings": embeddings, "metadatas": metadatas}
        )

    def query_top_k_chunks(self, query_embedding, k, where=None) -> List[ContextChunk]:
        self.queries.append({"query_embedding": query_embedding, "k": k, "where": where})
        return [
            ContextChunk(
                text="ctx",
                doc_id="doc",
                chunk_index=0,
                score=0.5,
                metadata={"doc_id": "doc", "chunk_index": 0},
            )
        ]

    def delete_document(self, doc_id: str) -> bool:
        self.deleted_docs.append(doc_id)
        return True

    def wipe(self) -> None:
        self.wiped += 1

    def delete_where(self, where: Dict[str, Any]) -> bool:
        self.deleted_where.append(where)
        return True

    def dump_all(self, where: Optional[Dict[str, Any]] = None, batch_size: int = 1000):
        return self.dump_payload


def test_ingest_document_uses_split_lines_for_netlist_extensions() -> None:
    db = _FakeDB()
    embed = _FakeEmbedder()
    chunker = _FakeChunker()

    rag = KnowledgeRagService(db=db, embedder=embed, chunker=chunker)
    n = rag.ingest_document(doc_id="circuit.net", text="line1\nline2\nline3", user_id="u1", extra_metadata={"a": 1})

    assert n == 3
    assert chunker.used_split_lines == 1
    assert chunker.used_split == 0

    up = db.upserts[0]
    assert up["ids"] == ["circuit.net:0", "circuit.net:1", "circuit.net:2"]
    assert up["metadatas"][0]["user_id"] == "u1"
    assert up["metadatas"][0]["a"] == 1


def test_ingest_document_uses_split_for_regular_documents() -> None:
    db = _FakeDB()
    embed = _FakeEmbedder()
    chunker = _FakeChunker()

    rag = KnowledgeRagService(db=db, embedder=embed, chunker=chunker)
    n = rag.ingest_document(doc_id="notes.txt", text="some text")

    assert n == 2
    assert chunker.used_split == 1
    assert chunker.used_split_lines == 0


def test_ingest_document_returns_zero_on_invalid_inputs() -> None:
    rag = KnowledgeRagService(db=_FakeDB(), embedder=_FakeEmbedder(), chunker=_FakeChunker())
    assert rag.ingest_document(doc_id="", text="x") == 0
    assert rag.ingest_document(doc_id="d", text="") == 0


def test_retrieve_context_merges_where_with_user_id() -> None:
    db = _FakeDB()
    embed = _FakeEmbedder()
    rag = KnowledgeRagService(db=db, embedder=embed, chunker=_FakeChunker())

    ctx = rag.retrieve_context("query", k=3, user_id="u1", where={"doc_id": "d"})
    assert ctx and isinstance(ctx[0], ContextChunk)

    q = db.queries[0]
    assert q["k"] == max(3 * 3, 10)  # service over-fetches for reranking: max(k*3, 10)
    assert q["where"] == {"$and": [{"doc_id": "d"}, {"user_id": "u1"}]}


def test_remove_document_delegates_correctly() -> None:
    db = _FakeDB()
    rag = KnowledgeRagService(db=db, embedder=_FakeEmbedder(), chunker=_FakeChunker())

    assert rag.remove_document("doc") is True
    assert db.deleted_docs == ["doc"]

    assert rag.remove_document("doc", user_id="u1") is True
    assert db.deleted_where[-1] == {"$and": [{"doc_id": "doc"}, {"user_id": "u1"}]}


def test_wipe_all_admin_vs_user() -> None:
    db = _FakeDB()
    rag = KnowledgeRagService(db=db, embedder=_FakeEmbedder(), chunker=_FakeChunker())

    assert rag.wipe_all() is True
    assert db.wiped == 1

    assert rag.wipe_all(user_id="u1") is True
    assert db.deleted_where[-1] == {"user_id": "u1"}


def test_synchronize_index_reembeds_and_reinserts() -> None:
    db = _FakeDB()
    embed = _FakeEmbedder()
    rag = KnowledgeRagService(db=db, embedder=embed, chunker=_FakeChunker())

    db.dump_payload = (
        ["d:0", "d:1"],
        ["text0", "text1"],
        [{"doc_id": "d", "chunk_index": 0}, {"doc_id": "d", "chunk_index": 1}],
    )

    n = rag.synchronize_index(user_id="u1")
    assert n == 2

    # For user_id -> delete_where used, not wipe()
    assert db.wiped == 0
    assert db.deleted_where[-1] == {"user_id": "u1"}
    assert db.upserts  # reinsert happened
