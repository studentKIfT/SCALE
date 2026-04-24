from __future__ import annotations

import hashlib
import re
import uuid
from typing import Any, Dict, List, Optional

from sqlalchemy import select

try:
    # Only available when running inside the Flask app
    from flask import g, has_request_context
except Exception:  # pragma: no cover
    g = None

    def has_request_context() -> bool:  # type: ignore
        return False


from .session import db_session, db_transaction
from .models.models import (
    KbChunk,
    KbDocument,
    KbIndexJob,
    KbVectorMap,
)

from .user_interactor import UserRepository

class KnowledgeBaseRepository:
    """KB documents, chunks, vector mappings, and indexing jobs."""

    def create_document_record(
        self,
        name: str,
        source_type: str,
        storage_uri: str,
        uploaded_by: uuid.UUID,
        sha256: Optional[str] = None,
    ) -> KbDocument:
        uid = UserRepository._to_uuid(uploaded_by)
        if not name or not source_type or not storage_uri:
            raise ValueError("name, source_type, storage_uri are required")

        source_type = source_type.upper().strip()
        if source_type not in ("PDF", "MD", "TXT"):
            raise ValueError("source_type must be one of: PDF, MD, TXT")

        if sha256 is None:
            local_path = storage_uri
            if storage_uri.startswith("file://"):
                local_path = storage_uri[len("file://"):]
            try:
                h = hashlib.sha256()
                with open(local_path, "rb") as f:
                    for chunk in iter(lambda: f.read(1024 * 1024), b""):
                        h.update(chunk)
                sha256 = h.hexdigest()
            except FileNotFoundError:
                raise ValueError("sha256 is required when storage_uri is not a local file")

        if not re.fullmatch(r"[0-9a-fA-F]{64}", sha256 or ""):
            raise ValueError("sha256 must be a 64-hex string")

        with db_transaction() as s:
            doc = KbDocument(
                name=name,
                source_type=source_type,
                storage_uri=storage_uri,
                status="PENDING",
                sha256=(sha256 or "").lower(),
                uploaded_by=uid,
            )
            s.add(doc)
            s.flush()
            return doc

    def get_document_by_id(self, document_id: uuid.UUID) -> Optional[KbDocument]:
        did = UserRepository._to_uuid(document_id)
        with db_session() as s:
            return s.get(KbDocument, did)

    def get_uploaded_documents(self) -> List[KbDocument]:
        with db_session() as s:
            stmt = select(KbDocument).order_by(KbDocument.created_at.desc())  #.where(KbDocument.uploaded_by == uid)
            return list(s.execute(stmt).scalars().all())

    def update_document_status(self, document_id: uuid.UUID, status: str) -> bool:
        did = UserRepository._to_uuid(document_id)
        status = (status or "").upper().strip()
        if status not in ("PENDING", "ACTIVE", "DEPRECATED"):
            raise ValueError("invalid status")
        with db_transaction() as s:
            doc = s.get(KbDocument, did)
            if doc is None:
                return False
            doc.status = status
            doc.updated_at = UserRepository._now()
            s.flush()
        return True

    def save_chunks(self, document_id: uuid.UUID, chunks: List[Dict[str, Any]]) -> List[KbChunk]:
        did = UserRepository._to_uuid(document_id)
        if not chunks:
            return []
        objs: List[KbChunk] = []
        for c in chunks:
            idx = c.get("index", c.get("chunk_index"))
            text = c.get("text", c.get("chunk_text"))
            meta = c.get("metadata", c.get("metadata_json", {}))
            if idx is None or text is None:
                raise ValueError("Each chunk must contain index and text")
            objs.append(KbChunk(document_id=did, chunk_index=int(idx), chunk_text=str(text), metadata_json=meta or {}))

        with db_transaction() as s:
            s.add_all(objs)
            s.flush()
            return objs

    def get_chunks_for_document(self, document_id: uuid.UUID) -> List[KbChunk]:
        did = UserRepository._to_uuid(document_id)
        with db_session() as s:
            stmt = select(KbChunk).where(KbChunk.document_id == did).order_by(KbChunk.chunk_index.asc())
            return list(s.execute(stmt).scalars().all())

    def map_chunks_to_vectors(self, chunk_id_to_chroma_id: Dict[uuid.UUID, str], embedding_model: str) -> None:
        if not chunk_id_to_chroma_id:
            return
        if not embedding_model:
            raise ValueError("embedding_model is required")

        with db_transaction() as s:
            for chunk_id, chroma_id in chunk_id_to_chroma_id.items():
                cid = UserRepository._to_uuid(chunk_id)
                existing = s.get(KbVectorMap, cid)
                if existing is None:
                    s.add(KbVectorMap(chunk_id=cid, chroma_id=chroma_id, embedding_model=embedding_model))
                else:
                    existing.chroma_id = chroma_id
                    existing.embedding_model = embedding_model
            s.flush()

    def get_vectors_by_chunks(self, chunk_ids: List[uuid.UUID]) -> List[KbVectorMap]:
        if not chunk_ids:
            return []
        ids = [UserRepository._to_uuid(x) for x in chunk_ids]
        with db_session() as s:
            stmt = select(KbVectorMap).where(KbVectorMap.chunk_id.in_(ids))
            return list(s.execute(stmt).scalars().all())

    def create_index_job(self, user_id: uuid.UUID, job_type: str) -> KbIndexJob:
        uid = UserRepository._to_uuid(user_id)
        job_type = (job_type or "").upper().strip()
        if job_type not in ("INGEST", "SYNC"):
            raise ValueError("job_type must be INGEST or SYNC")
        with db_transaction() as s:
            job = KbIndexJob(triggered_by=uid, job_type=job_type, status="RUNNING")
            s.add(job)
            s.flush()
            return job

    def fail_job(self, job_id: uuid.UUID, error: str) -> None:
        jid = UserRepository._to_uuid(job_id)
        with db_transaction() as s:
            job = s.get(KbIndexJob, jid)
            if job is None:
                return
            job.status = "FAILED"
            job.error_text = (error or "").strip() or "Unknown error"
            job.finished_at = UserRepository._now()
            s.flush()

    def delete_document(self, document_id: uuid.UUID) -> bool:
        """Hard-delete a document and all its chunks (cascade via FK).
        Returns True if the document existed, False if it was not found."""
        did = UserRepository._to_uuid(document_id)
        with db_transaction() as s:
            doc = s.get(KbDocument, did)
            if doc is None:
                return False
            s.delete(doc)
            s.flush()
            return True

    def get_documents_by_status(self, status: str) -> List[KbDocument]:
        """Return all documents with the given status (PENDING / ACTIVE / DEPRECATED)."""
        status = (status or "").upper().strip()
        with db_session() as s:
            stmt = (
                select(KbDocument)
                .where(KbDocument.status == status)
                .order_by(KbDocument.created_at.asc())
            )
            return list(s.execute(stmt).scalars().all())

    def find_document_by_sha256(
        self, sha256: str, user_id: Optional[uuid.UUID] = None
    ) -> Optional[KbDocument]:
        """Return the first document matching the given SHA-256 hash regardless
        of status.  If user_id is provided, also filter by uploaded_by.
        The caller is responsible for inspecting doc.status."""
        sha256 = sha256.lower()
        with db_session() as s:
            stmt = select(KbDocument).where(KbDocument.sha256 == sha256)
            if user_id is not None:
                uid = UserRepository._to_uuid(user_id)
                stmt = stmt.where(KbDocument.uploaded_by == uid)
            return s.execute(stmt).scalars().first()

    def complete_job(self, job_id: uuid.UUID) -> None:
        jid = UserRepository._to_uuid(job_id)
        with db_transaction() as s:
            job = s.get(KbIndexJob, jid)
            if job is None:
                return
            job.status = "DONE"
            job.finished_at = UserRepository._now()
            job.error_text = None
            s.flush()

