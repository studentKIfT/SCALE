from sqlalchemy.exc import IntegrityError

from src.orchestrator.db.session import db_transaction
from src.orchestrator.db.models.models import KbDocument, KbChunk, KbVectorMap
from src.orchestrator.service.errors import Validation, Conflict


def create_kb_document(name: str, source_type: str, storage_uri: str, sha256: str, uploaded_by):
    """
    INSERT in the kb_document.
    Unique: (uploaded_by, sha256)
    """
    name = (name or "").strip()
    source_type = (source_type or "").strip()
    storage_uri = (storage_uri or "").strip()
    sha256 = (sha256 or "").strip()

    if not name or not source_type or not storage_uri or not sha256:
        raise Validation("name, source_type, storage_uri, sha256 are required")
    if source_type not in ("PDF", "MD", "TXT"):
        raise Validation("source_type must be PDF/MD/TXT")

    with db_transaction() as s:
        doc = KbDocument(
            name=name,
            source_type=source_type,
            storage_uri=storage_uri,
            sha256=sha256,
            uploaded_by=uploaded_by,
            status="PENDING",
        )
        s.add(doc)
        try:
            s.flush()
        except IntegrityError:
            raise Conflict("document already exists for this user+sha256")

        return doc.document_id


def add_kb_chunk(document_id, chunk_index: int, chunk_text: str, metadata_json=None):
    """
    INSERT in the kb_chunk. Unique: (document_id, chunk_index)
    """
    chunk_text = (chunk_text or "").strip()
    if chunk_index is None or int(chunk_index) < 0:
        raise Validation("chunk_index must be >= 0")
    if not chunk_text:
        raise Validation("chunk_text is required")

    with db_transaction() as s:
        chunk = KbChunk(
            document_id=document_id,
            chunk_index=int(chunk_index),
            chunk_text=chunk_text,
            metadata_json=(metadata_json or {}),
        )
        s.add(chunk)
        try:
            s.flush()
        except IntegrityError:
            raise Conflict("chunk (document_id, chunk_index) already exists or FK invalid")

        return chunk.chunk_id


def map_chunk_to_chroma(chunk_id, chroma_id: str, embedding_model: str):
    """
    INSERT in the kb_vector_map.
    """
    chroma_id = (chroma_id or "").strip()
    embedding_model = (embedding_model or "").strip()
    if not chroma_id or not embedding_model:
        raise Validation("chroma_id and embedding_model are required")

    with db_transaction() as s:
        m = KbVectorMap(chunk_id=chunk_id, chroma_id=chroma_id, embedding_model=embedding_model)
        s.add(m)
        try:
            s.flush()
        except IntegrityError:
            raise Conflict("chroma_id already exists or chunk_id invalid")

        return True
