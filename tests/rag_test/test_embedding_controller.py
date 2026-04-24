
from __future__ import annotations

import math
import pytest

from src.llm_services.knowledge_rag.embedding_controller import EmbeddingController


def test_embed_texts_returns_vectors_for_strings() -> None:
    e = EmbeddingController(model_name="dummy-model")
    vecs = e.embed_texts(["abc", ""])

    assert len(vecs) == 2
    assert all(isinstance(v, list) for v in vecs)
    assert all(all(isinstance(x, float) for x in v) for v in vecs)


def test_embed_texts_empty_or_wrong_type_returns_empty() -> None:
    e = EmbeddingController(model_name="dummy-model")
    assert e.embed_texts([]) == []
    assert e.embed_texts(None) == []  # type: ignore[arg-type]


def test_embed_texts_raises_on_non_string_items() -> None:
    e = EmbeddingController(model_name="dummy-model")
    with pytest.raises(ValueError):
        e.embed_texts(["ok", 123])  # type: ignore[list-item]


def test_embed_query_empty_returns_empty() -> None:
    e = EmbeddingController(model_name="dummy-model")
    assert e.embed_query("") == []
    assert e.embed_query("   ") == []


def test_embed_query_returns_single_vector() -> None:
    e = EmbeddingController(model_name="dummy-model")
    v = e.embed_query("hello")
    assert isinstance(v, list)
    assert v  # non-empty


def test_embed_raises_on_nan_or_inf(monkeypatch: pytest.MonkeyPatch) -> None:
    e = EmbeddingController(model_name="dummy-model")

    class _BadModel:
        def encode(self, texts, normalize_embeddings=True):
            class _Arr(list):
                def tolist(self):
                    return list(self)
            return _Arr([[math.nan, 0.0, 1.0] for _ in texts])

    monkeypatch.setattr(e, "_model", _BadModel())
    with pytest.raises(ValueError):
        e.embed_texts(["x"])
