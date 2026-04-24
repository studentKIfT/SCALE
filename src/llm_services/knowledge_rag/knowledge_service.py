from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

from .chunker import TextChunker
from .dtos import ContextChunk
from .embedding_controller import EmbeddingController
from .vector_db import IVectorDataBase


def _merge_where(base: Optional[Dict[str, Any]], extra: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    if base and extra:
        return {"$and": [base, extra]}
    return base or extra


class KnowledgeRagService:
    def __init__(
        self,
        db: IVectorDataBase,
        embedder: EmbeddingController,
        chunker: Optional[TextChunker] = None,
    ) -> None:
        self._db = db
        self._embedder = embedder
        self._chunker = chunker or TextChunker()

    def ingest_document(
        self,
        doc_id: str,
        text: str,
        user_id: Optional[str] = None,
        extra_metadata: Optional[Dict[str, Any]] = None,
    ) -> int:
        if not isinstance(doc_id, str) or not doc_id.strip():
            return 0
        if not isinstance(text, str) or not text.strip():
            return 0

        doc_id = doc_id.strip()
        _NETLIST_EXTS = {".net", ".cir", ".sp", ".spice", ".spi", ".sub", ".lib", ".md"}
        _ext = ("." + doc_id.rsplit(".", 1)[-1].lower()) if "." in doc_id else ""
        if _ext in _NETLIST_EXTS:
            chunks = self._chunker.split_lines(text)
        else:
            chunks = self._chunker.split(text)
        if not chunks:
            return 0

        embeddings = self._embedder.embed_texts(chunks)
        if not embeddings or len(embeddings) != len(chunks):
            return 0

        ids: List[str] = []
        metadatas: List[Dict[str, Any]] = []

        for idx, chunk in enumerate(chunks):
            ids.append(f"{doc_id}:{idx}")

            md: Dict[str, Any] = {
                "doc_id": doc_id,
                "chunk_index": idx,
            }

            section_title = self._extract_section_title(chunk)
            if section_title:
                md["section_title"] = section_title

            if user_id is not None:
                md["user_id"] = str(user_id)

            if extra_metadata:
                md.update(extra_metadata)

            metadatas.append(md)

        self._db.upsert_chunks(
            ids=ids,
            documents=chunks,
            embeddings=embeddings,
            metadatas=metadatas,
        )
        return len(chunks)

    def retrieve_context(
        self,
        query: str,
        k: int = 5,
        user_id: Optional[str] = None,
        where: Optional[Dict[str, Any]] = None,
    ) -> List[ContextChunk]:
        if not isinstance(query, str) or not query.strip():
            return []
        if not isinstance(k, int) or k <= 0:
            return []

        expanded_query = self._expand_query(query)
        q_emb = self._embedder.embed_query(expanded_query)
        if not q_emb:
            return []

        user_where = {"user_id": str(user_id)} if user_id is not None else None
        final_where = _merge_where(where, user_where)

        raw_results = self._db.query_top_k_chunks(
            query_embedding=q_emb,
            k=max(k * 3, 10),
            where=final_where,
        )

        reranked = self._rerank_results(expanded_query, raw_results)
        return reranked[:k]

    def _rerank_results(self, query: str, results: List[ContextChunk]) -> List[ContextChunk]:
        query_lower = query.lower()
        query_terms = self._tokenize(query_lower)

        def chunk_score(chunk: ContextChunk) -> float:
            text = (chunk.text or "").lower()
            metadata = chunk.metadata or {}
            section_title = str(metadata.get("section_title", "")).lower()

            base_distance = float(chunk.score)

            overlap_count = sum(1 for t in query_terms if t in text)
            section_overlap_count = sum(1 for t in query_terms if t in section_title)

            exact_bonus = 0.0

            if ".tran" in query_lower and ".tran" in text:
                exact_bonus += 0.20
            if ".dc" in query_lower and ".dc" in text:
                exact_bonus += 0.20
            if "resistor" in query_lower and "resistor" in text:
                exact_bonus += 0.15
            if "transient analysis" in query_lower and "transient analysis" in text:
                exact_bonus += 0.20
            if "dc analysis" in query_lower and "dc analysis" in text:
                exact_bonus += 0.20
            if "general form" in text:
                exact_bonus += 0.05

            return base_distance - 0.03 * overlap_count - 0.05 * section_overlap_count - exact_bonus

        reranked = sorted(results, key=chunk_score)

        for chunk in reranked:
            chunk.metadata = dict(chunk.metadata or {})
            chunk.metadata["reranked"] = True

        return reranked

    def _extract_section_title(self, chunk: str) -> Optional[str]:
        lines = [line.strip() for line in chunk.splitlines() if line.strip()]
        if not lines:
            return None

        first_line = lines[0]
        if len(first_line) <= 120:
            return first_line
        return None

    def _tokenize(self, text: str) -> List[str]:
        return re.findall(r"[a-zA-Z0-9._+-]+", text)

    def remove_document(self, doc_id: str, user_id: Optional[str] = None) -> bool:
        if not isinstance(doc_id, str) or not doc_id.strip():
            return False
        doc_id = doc_id.strip()

        if user_id is None:
            return self._db.delete_document(doc_id)

        where = {"$and": [{"doc_id": doc_id}, {"user_id": str(user_id)}]}
        if hasattr(self._db, "delete_where"):
            return self._db.delete_where(where)
        return False
    
    def wipe_all(self, user_id: Optional[str] = None) -> bool:
        if user_id is None:
            self._db.wipe()
            return True

        where = {"user_id": str(user_id)}
        if hasattr(self._db, "delete_where"):
            return self._db.delete_where(where)
        return False

    def synchronize_index(self, user_id: Optional[str] = None) -> int:
        where = {"user_id": str(user_id)} if user_id is not None else None

        if not hasattr(self._db, "dump_all"):
            return 0

        ids, docs, metas = self._db.dump_all(where=where)
        if not ids:
            return 0

        embeddings = self._embedder.embed_texts(docs)
        if not embeddings or len(embeddings) != len(docs):
            return 0

        if where is None:
            self._db.wipe()
        else:
            self._db.delete_where(where)

        self._db.upsert_chunks(ids=ids, documents=docs, embeddings=embeddings, metadatas=metas)
        return len(ids)

    reindex = synchronize_index
    
    
    def _expand_query(self, query: str) -> str:
        q = query.strip()
        q_lower = q.lower()

        additions = []

        if "transient analysis" in q_lower and ".tran" not in q_lower:
            additions.extend([".tran", "transient"])
        if "dc analysis" in q_lower and ".dc" not in q_lower:
            additions.extend([".dc", ".op", "dc sweep"])
        if "resistor" in q_lower:
            additions.extend(["RXXXXXXX", "netlist", "resistance"])
        if "netlist" in q_lower and "spice" in q_lower:
            additions.extend(["syntax", "general form"])

        if additions:
            return q + " " + " ".join(additions)
        return q