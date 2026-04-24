
from __future__ import annotations

import math
from typing import Any, Dict, List

import pytest

from src.llm_services.knowledge_rag.vector_db import VectorDatabase
from src.llm_services.knowledge_rag.dtos import ContextChunk


def test_upsert_chunks_noop_on_empty_inputs() -> None:
    db = VectorDatabase(persist_dr=":memory:")
    db.upsert_chunks(ids=[], documents=[], embeddings=[], metadatas=[])  # should not raise


def test_upsert_chunks_validates_lengths() -> None:
    db = VectorDatabase(persist_dr=":memory:")
    with pytest.raises(ValueError):
        db.upsert_chunks(ids=["a"], documents=["doc"], embeddings=[[1.0]], metadatas=[{"doc_id": "d"}, {"doc_id": "d2"}])


def test_upsert_chunks_validates_content() -> None:
    db = VectorDatabase(persist_dr=":memory:")

    with pytest.raises(ValueError):
        db.upsert_chunks(ids=[" "], documents=["doc"], embeddings=[[1.0]], metadatas=[{"doc_id": "d"}])

    with pytest.raises(ValueError):
        db.upsert_chunks(ids=["a"], documents=[" "], embeddings=[[1.0]], metadatas=[{"doc_id": "d"}])

    with pytest.raises(ValueError):
        db.upsert_chunks(ids=["a"], documents=["doc"], embeddings=[[]], metadatas=[{"doc_id": "d"}])

    with pytest.raises(ValueError):
        db.upsert_chunks(ids=["a"], documents=["doc"], embeddings=[["x"]], metadatas=[{"doc_id": "d"}])  # type: ignore[list-item]

    with pytest.raises(ValueError):
        db.upsert_chunks(ids=["a"], documents=["doc"], embeddings=[[math.inf]], metadatas=[{"doc_id": "d"}])

    with pytest.raises(ValueError):
        db.upsert_chunks(ids=["a"], documents=["doc"], embeddings=[[1.0]], metadatas=["nope"])  # type: ignore[arg-type]

    with pytest.raises(ValueError):
        db.upsert_chunks(ids=["a"], documents=["doc"], embeddings=[[1.0]], metadatas=[{"doc_id": "   "}])

    # Valid call should not raise
    db.upsert_chunks(ids=["a"], documents=["doc"], embeddings=[[1.0, 2.0]], metadatas=[{"doc_id": "d", "chunk_index": 0}])


def test_query_top_k_chunks_validates_inputs() -> None:
    db = VectorDatabase(persist_dr=":memory:")

    assert db.query_top_k_chunks(query_embedding=[1.0], k=0) == []
    assert db.query_top_k_chunks(query_embedding=[], k=3) == []
    with pytest.raises(ValueError):
        db.query_top_k_chunks(query_embedding=["x"], k=3)  # type: ignore[list-item]
    with pytest.raises(ValueError):
        db.query_top_k_chunks(query_embedding=[math.nan], k=3)

    with pytest.raises(ValueError):
        db.query_top_k_chunks(query_embedding=[1.0], k=3, where="not-a-dict")  # type: ignore[arg-type]


def test_query_top_k_chunks_maps_to_context_chunks() -> None:
    db = VectorDatabase(persist_dr=":memory:")

    # Upsert two chunks
    db.upsert_chunks(
        ids=["doc:0", "doc:1"],
        documents=["chunk0", "chunk1"],
        embeddings=[[1.0, 0.0], [0.0, 1.0]],
        metadatas=[{"doc_id": "doc", "chunk_index": 0}, {"doc_id": "doc", "chunk_index": 1}],
    )

    out = db.query_top_k_chunks(query_embedding=[1.0, 0.0], k=2)
    assert len(out) == 2
    assert isinstance(out[0], ContextChunk)
    assert out[0].doc_id == "doc"
    assert out[0].chunk_index in (0, 1)
    assert isinstance(out[0].score, float)


def test_delete_document_and_delete_where() -> None:
    db = VectorDatabase(persist_dr=":memory:")
    assert db.delete_document("") is False

    db.upsert_chunks(
        ids=["d:0"],
        documents=["text"],
        embeddings=[[1.0]],
        metadatas=[{"doc_id": "d", "chunk_index": 0, "user_id": "u1"}],
    )
    assert db.delete_document("d") is True

    # delete_where
    db.upsert_chunks(
        ids=["d2:0"],
        documents=["text2"],
        embeddings=[[1.0]],
        metadatas=[{"doc_id": "d2", "chunk_index": 0, "user_id": "u1"}],
    )
    assert db.delete_where({"user_id": "u1"}) is True
    assert db.delete_where({}) is False


def test_dump_all_paginates() -> None:
    db = VectorDatabase(persist_dr=":memory:")
    for i in range(5):
        db.upsert_chunks(
            ids=[f"doc:{i}"],
            documents=[f"chunk{i}"],
            embeddings=[[float(i)]],
            metadatas=[{"doc_id": "doc", "chunk_index": i}],
        )

    ids, docs, metas = db.dump_all(batch_size=2)
    assert len(ids) == 5
    assert len(docs) == 5
    assert len(metas) == 5
