from __future__ import annotations

import gc
import logging
import os
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional
import math
from typing import Tuple

# Must be set before chromadb is imported so the telemetry module never
# attempts to fire events (the posthog signature mismatch causes warnings).
os.environ.setdefault("ANONYMIZED_TELEMETRY", "False")
logging.getLogger("chromadb").setLevel(logging.ERROR)
logging.getLogger("chromadb.telemetry").setLevel(logging.ERROR)

import chromadb
from chromadb.config import Settings
from .dtos import ContextChunk
DEFAULT_COLLECTION_NAME = "knowledge_embedded_bank"


class IVectorDataBase(ABC):

    @abstractmethod
    def upsert_chunks(
                  self,
                  ids: List[str],
                  documents: List[str],
                  embeddings: List[List[float]],
                  metadatas: List[Dict[str, Any]]
                  ) -> None:
                  raise NotImplementedError()


    @abstractmethod
    def query_top_k_chunks(
                  self,
                  query_embedding: List[float],
                  k: int,
                  where: Optional[Dict[str, Any]] = None,
                  ) -> List[ContextChunk]:
                    raise NotImplementedError()


    @abstractmethod
    def delete_document(
                    self,
                    doc_id: str
                    ) -> bool:
                    raise NotImplementedError()


    @abstractmethod
    def wipe(self) -> None:
        raise NotImplementedError()


    @abstractmethod
    def delete_where(self, where: Dict[str, Any]) -> bool:
        raise NotImplementedError()

    @abstractmethod
    def dump_all(
        self,
        where: Optional[Dict[str, Any]] = None,
        batch_size: int = 1000,
        ) -> Tuple[List[str], List[str], List[Dict[str, Any]]]:
        raise NotImplementedError()



class VectorDatabase(IVectorDataBase):

    def __init__(self,
                     persist_dr: str = "./chroma_data",
                     collection_name: str = DEFAULT_COLLECTION_NAME,
                    ) -> None:
                self._client = chromadb.PersistentClient(path=persist_dr,  settings=Settings(anonymized_telemetry=False))
                self._collection_name = collection_name
                self._collection = self._client.get_or_create_collection(name=collection_name)

    def close(self) -> None:
        """Release ChromaDB file handles. Must be called before deleting the
        storage directory on Windows, where open handles block deletion."""
        self._collection = None
        self._client = None
        gc.collect()

    def upsert_chunks(
                        self,
                        ids:List[str],
                        documents:List[str],
                        embeddings:List[List[float]],
                        metadatas:List[Dict[str, Any]]
                        ) -> None:
                if not ids or not documents or not embeddings or not metadatas:
                        return
                if not (len(ids) == len(documents) == len(embeddings) == len(metadatas)):
                        raise ValueError("All input lists must have the same length")
                for i in range(len(ids)):
                        _id = ids[i]
                        doc = documents[i]
                        emb = embeddings[i]
                        meta = metadatas[i]
                        if not isinstance(_id, str) or not _id.strip():
                                raise ValueError(f"ids[{i}] must be a non-empty string")
                        if not isinstance(doc, str) or not doc.strip():
                                raise ValueError(f"documents[{i}] must be a non-empty string")
                        if not isinstance(emb, list) or len(emb) == 0:
                                raise ValueError(f"embeddings[{i}] must be a non-empty list")
                        if not all(isinstance(x, (int, float)) for x in emb):
                                raise ValueError(f"embeddings[{i}] must contain only numbers")
                        if not all(math.isfinite(float(x)) for x in emb):
                                raise ValueError(f"embeddings[{i}] contains NaN/inf")
                        if not isinstance(meta, dict):
                            raise ValueError(f"metadatas[{i}] must be a dict")
                        if "doc_id" not in meta or meta["doc_id"] is None or str(meta["doc_id"]).strip() == "":
                            raise ValueError(f"metadatas[{i}] must contain non-empty 'doc_id'")
                try:
                    self._collection.upsert(
                    ids=ids,
                    documents=documents,
                    embeddings=embeddings,
                    metadatas=metadatas
                    )
                except Exception as e:
                    raise RuntimeError(f"Chroma upsert failed: {e}") from e



    def query_top_k_chunks(
                        self,
                        query_embedding: List[float],
                        k: int,
                        where: Optional[Dict[str, Any]] = None
                        ) -> List [ContextChunk]:
                if not isinstance(k, int) or k <= 0:
                        return []
                if where is not None and not isinstance(where, dict):
                        raise ValueError("where must be a dict or None")
                if not isinstance(query_embedding, list) or len(query_embedding) == 0:
                        return []
                if not all(isinstance(x, (int, float)) for x in query_embedding):
                        raise ValueError("query_embedding must be a list of numbers")
                if not all(math.isfinite(float(x)) for x in query_embedding):
                        raise ValueError("query_embedding contains NaN/inf")
                try:
                    res = self._collection.query(
                    query_embeddings=[query_embedding],
                    n_results=k,
                    where=where,
                    include=["documents", "metadatas", "distances"]
                    )
                except Exception as e:
                        raise RuntimeError(f"Chroma query failed: {e}") from e

                if not isinstance(res, dict):
                    return []
                docs_batch = res.get("documents", [[]])
                metas_batch = res.get("metadatas", [[]])
                distances_batch = res.get("distances", [[]])
                docs = docs_batch[0] if docs_batch else []
                metas = metas_batch[0] if metas_batch else []
                dists = distances_batch[0] if distances_batch else []
                out: List[ContextChunk] = []
                for i in range(min(len(docs), len(metas), len(dists))):
                        md = metas[i] or {}
                        try:
                            dist = float(dists[i])
                        except (TypeError, ValueError):
                                continue
                        out.append(
                                ContextChunk(
                                        text=docs[i],
                                        doc_id=md.get("doc_id"),
                                        chunk_index=md.get("chunk_index"),
                                        score=dist,
                                        metadata=md
                                )
                        )
                return out

    def delete_document(self, doc_id: str) -> bool:
        if not isinstance(doc_id, str) or not doc_id.strip():
                return False
        doc_id = doc_id.strip()
        try:
            self._collection.delete(where={"doc_id": doc_id})
            return True
        except Exception:
            return False

    def wipe(self) -> None:
        try:
            self._client.delete_collection(name=self._collection_name)
        finally:
            self._collection = self._client.get_or_create_collection(name=self._collection_name)

    def delete_where(self, where: Dict[str, Any]) -> bool:
        if not isinstance(where, dict) or not where:
            return False
        try:
            self._collection.delete(where=where)
            return True
        except Exception:
            return False

    def dump_all(
        self,
        where: Optional[Dict[str, Any]] = None,
        batch_size: int = 1000,
    ) -> Tuple[List[str], List[str], List[Dict[str, Any]]]:
        ids: List[str] = []
        docs: List[str] = []
        metas: List[Dict[str, Any]] = []

        offset = 0
        while True:
            try:
                res = self._collection.get(
                where=where,
                include=["documents", "metadatas"],
                limit=batch_size,
                offset=offset,
               )
            except TypeError:
                res = self._collection.get(where=where, include=["documents", "metadatas"])
                return (
                    res.get("ids", []) or [],
                    res.get("documents", []) or [],
                    res.get("metadatas", []) or [],
               )

            batch_ids = res.get("ids", []) or []
            batch_docs = res.get("documents", []) or []
            batch_metas = res.get("metadatas", []) or []

            if not batch_ids:
                break

            ids.extend(batch_ids)
            docs.extend(batch_docs)
            metas.extend(batch_metas)

            if len(batch_ids) < batch_size:
                break
            offset += batch_size

        return ids, docs, metas
