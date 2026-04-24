from __future__ import annotations

import os
import sys
import types
from pathlib import Path
from typing import Any, Dict, List

# --- Prevent import-time crash in chunker.py ---
os.environ.setdefault("CHUNK_SIZE", "1200")
os.environ.setdefault("OVERLAP", "200")

# --- Ensure project root import works ---
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

# --- Stub sentence_transformers (avoid installing torch) ---
if "sentence_transformers" not in sys.modules:
    st = types.ModuleType("sentence_transformers")

    class SentenceTransformer:
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            pass

        def encode(self, texts: Any, normalize_embeddings: bool = True) -> List[List[float]]:
            if isinstance(texts, str):
                texts = [texts]
            return [[float(len(t)), 0.0, 1.0] for t in texts]

    st.SentenceTransformer = SentenceTransformer
    sys.modules["sentence_transformers"] = st

# --- Stub chromadb + chromadb.config.Settings (so vector_db import works) ---
if "chromadb" not in sys.modules:
    chromadb = types.ModuleType("chromadb")
    chromadb.__path__ = []  # behave like a package

    chromadb_config = types.ModuleType("chromadb.config")

    class Settings:
        def __init__(self, **kwargs: Any) -> None:
            self.kwargs = kwargs

    chromadb_config.Settings = Settings

    sys.modules["chromadb"] = chromadb
    sys.modules["chromadb.config"] = chromadb_config

    class _Collection:
        def __init__(self) -> None:
            self._items: List[Dict[str, Any]] = []

        def upsert(self, *, ids, documents, embeddings, metadatas) -> None:
            for _id, doc, emb, md in zip(ids, documents, embeddings, metadatas):
                self._items.append({"id": _id, "doc": doc, "emb": emb, "md": md})

        def query(self, *, query_embeddings, n_results: int, where=None, include=None) -> Dict[str, Any]:
            docs = [x["doc"] for x in self._items][:n_results]
            metas = [x["md"] for x in self._items][:n_results]
            dists = [0.0 for _ in docs]
            return {"documents": [docs], "metadatas": [metas], "distances": [dists]}

        def delete(self, *, where=None, ids=None) -> None:
            if ids:
                ids = set(ids)
                self._items = [x for x in self._items if x["id"] not in ids]
                return
            if isinstance(where, dict) and "doc_id" in where:
                target = where["doc_id"]
                self._items = [x for x in self._items if x["md"].get("doc_id") != target]

        def get(self, *, where=None, include=None, limit=None, offset=0) -> Dict[str, Any]:
            items = self._items[offset:]
            if limit is not None:
                items = items[:limit]
            return {
                "ids": [x["id"] for x in items],
                "documents": [x["doc"] for x in items],
                "metadatas": [x["md"] for x in items],
            }

    class PersistentClient:
        def __init__(self, path: str = "./chroma_data", settings: Any = None) -> None:
            self._cols: Dict[str, _Collection] = {}

        def get_or_create_collection(self, name: str):
            self._cols.setdefault(name, _Collection())
            return self._cols[name]

        def delete_collection(self, name: str) -> None:
            self._cols.pop(name, None)

    chromadb.PersistentClient = PersistentClient

# --- Stub openai (used by Perplexity/OpenAI providers) ---
if "openai" not in sys.modules:
    openai = types.ModuleType("openai")

    class _RespText:
        def __init__(self, text: str) -> None:
            self.text = text

    class _Responses:
        def __init__(self) -> None:
            self.last_kwargs: Dict[str, Any] = {}

        def create(self, *args: Any, **kwargs: Any) -> Any:
            self.last_kwargs = dict(kwargs)
            # Echo back the exact user_input passed as `input=...`
            echoed = kwargs.get("input", "")
            return types.SimpleNamespace(output_text=echoed)

    class _Msg:
        def __init__(self, content: str) -> None:
            self.content = content

    class _Choice:
        def __init__(self, content: str) -> None:
            self.message = _Msg(content)

    class _ChatResp:
        def __init__(self, content: str) -> None:
            self.choices = [_Choice(content)]

    class _Completions:
        """Mimics client.chat.completions.create(...)."""
        def __init__(self) -> None:
            self.last_kwargs: Dict[str, Any] = {}

        def create(self, *args: Any, **kwargs: Any) -> _ChatResp:
            self.last_kwargs = dict(kwargs)
            return _ChatResp('{"spiceCode":["* offline stub",".end"]}')

    class _Chat:
        def __init__(self) -> None:
            self.completions = _Completions()

    class OpenAI:
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            self.responses = _Responses()
            self.chat = _Chat()

    openai.OpenAI = OpenAI
    sys.modules["openai"] = openai