import os
from pathlib import Path
from flask import request
from flask_restx import Namespace, Resource
from flask_jwt_extended import jwt_required, get_jwt, get_jwt_identity
from sqlalchemy.exc import IntegrityError

from src.orchestrator.api.schemas import get_kb_schemas
from src.orchestrator.db import knowledge_db_interactor

kb_ns = Namespace('kb', description='Knowledge base management (admin only)')
schemas = get_kb_schemas(kb_ns)

_PROJECT_ROOT = Path(__file__).parent.parent.parent.parent
KB_DIR = Path(os.environ.get('KB_DIR', str(_PROJECT_ROOT / 'data' / 'knowledgebase')))
# ============================================================================
# INTERNAL HELPERS
# ============================================================================

def _require_admin():
    """Abort with 403 if the JWT caller is not an admin."""
    claims = get_jwt()
    if claims.get('role') != 'admin':
        kb_ns.abort(403, 'Admin access required')


def _serialize_document(doc) -> dict:
    return {
        'document_id': str(doc.document_id),
        'name': doc.name,
        'source_type': doc.source_type,
        'storage_uri': doc.storage_uri,
        'status': doc.status,
        'sha256': doc.sha256,
        'uploaded_by': str(doc.uploaded_by) if doc.uploaded_by else None,
        'created_at': doc.created_at.isoformat() if doc.created_at else None,
    }


def _read_document(storage_uri: str, source_type: str) -> str:
    """Read raw text content from a document file."""
    path = storage_uri
    if storage_uri.startswith("file://"):
        path = storage_uri[len("file://"):]

    if source_type in ('TXT', 'MD'):
        with open(path, 'r', encoding='utf-8', errors='replace') as f:
            return f.read()

    if source_type == 'PDF':
        import pypdf
        reader = pypdf.PdfReader(path)
        return '\n'.join(page.extract_text() or '' for page in reader.pages)


    raise ValueError(f"Unsupported source_type: {source_type}")


def _split_text(text: str, chunk_size: int = 1000, overlap: int = 150) -> list:
    """Split text into overlapping word-based chunks."""
    words = text.split()
    if not words:
        return []
    chunks = []
    step = max(1, chunk_size - overlap)
    i = 0
    while i < len(words):
        chunks.append(' '.join(words[i:i + chunk_size]))
        i += step
    return chunks


# ============================================================================
# DOCUMENT ENDPOINTS
# ============================================================================

@kb_ns.route('documents')
class KbDocumentList(Resource):

    @kb_ns.doc('list_kb_documents', security='BearerDev')
    @kb_ns.response(200, 'OK', schemas['kb_document_list_response'])
    @kb_ns.response(403, 'Admin access required', schemas['error_response'])
    @jwt_required()
    def get(self):
        """List all documents in the knowledge base."""
        _require_admin()
        docs = knowledge_db_interactor.get_uploaded_documents()
        return {
            'documents': [_serialize_document(d) for d in docs],
            'total': len(docs),
        }, 200

    @kb_ns.doc('register_kb_document', security='BearerDev')
    @kb_ns.expect(schemas['kb_document_register_request'], validate=False)
    @kb_ns.response(201, 'Document registered', schemas['kb_document_response'])
    @kb_ns.response(400, 'Validation error', schemas['error_response'])
    @kb_ns.response(403, 'Admin access required', schemas['error_response'])
    @kb_ns.response(409, 'Document already exists', schemas['error_response'])
    @jwt_required()
    def post(self):
        """Register a new document in the knowledge base (status set to PENDING).

        The document is not yet processed — call POST /kb/sync to ingest it.
        """
        _require_admin()
        data = request.get_json()
        if not data:
            kb_ns.abort(400, 'No data provided')
        path = KB_DIR
        if not path.exists():
            path.mkdir(parents=True, exist_ok=True)
        file_path = path / data.get('name', '')
        if not file_path.exists():
            kb_ns.abort(404, f'File not found in knowledgebase folder: {file_path}')
        storage_uri = f'file://{file_path.resolve()}'
        try:
            doc = knowledge_db_interactor.create_document_record(
                name=data.get('name', ''),
                source_type=data.get('source_type', ''),
                storage_uri=storage_uri,
                uploaded_by=get_jwt_identity(),
                sha256=data.get('sha256'),
            )
        except ValueError as exc:
            kb_ns.abort(400, str(exc))
        except IntegrityError:
            kb_ns.abort(409, 'A document with this sha256 already exists for this user')
        return _serialize_document(doc), 201

    @kb_ns.doc('delete_kb_document', security='BearerDev')
    @kb_ns.expect(schemas['kb_document_delete_request'], validate=False)
    @kb_ns.response(200, 'Document deleted', schemas['success_response'])
    @kb_ns.response(400, 'Missing document_id', schemas['error_response'])
    @kb_ns.response(403, 'Admin access required', schemas['error_response'])
    @kb_ns.response(404, 'Document not found', schemas['error_response'])
    @jwt_required()
    def delete(self):
        """Permanently delete a document and all its chunks from the knowledge base."""
        import os
        from src.llm_services import ai_controller

        _require_admin()
        data = request.get_json()
        if not data or not data.get('document_id'):
            kb_ns.abort(400, 'document_id is required')

        doc = knowledge_db_interactor.get_document_by_id(data['document_id'])
        if not doc:
            kb_ns.abort(404, 'Document not found')

        ai_controller.remove_document(str(doc.document_id))

        knowledge_db_interactor.delete_document(doc.document_id)

        storage_uri = doc.storage_uri or ''
        local_path = storage_uri[len('file://'):] if storage_uri.startswith('file://') else storage_uri
        if local_path:
            try:
                os.remove(local_path)
            except FileNotFoundError:
                pass

        return {'message': 'Document deleted'}, 200


# ============================================================================
# SYNC ENDPOINT
# ============================================================================

@kb_ns.route('sync')
class KbSync(Resource):

    @kb_ns.doc('sync_kb', security='BearerDev')
    @kb_ns.response(200, 'Sync completed', schemas['kb_sync_response'])
    @kb_ns.response(403, 'Admin access required', schemas['error_response'])
    @jwt_required()
    def post(self):
        """Synchronize the knowledge base.

        **PENDING documents** — read from disk, split into chunks, mark ACTIVE.
        If reading or chunking fails the document stays PENDING and the error
        is reported in the response; the rest of the sync continues.

        **DEPRECATED documents** — permanently deleted from the database
        (cascades to chunks and vector mappings).

        Returns a summary with the job_id and per-category counts.
        """
        _require_admin()

        job = knowledge_db_interactor.create_index_job(
            user_id=get_jwt_identity(),
            job_type='SYNC',
        )

        ingested = 0
        deprecated_removed = 0
        failed_docs = []

        try:
            for doc in knowledge_db_interactor.get_documents_by_status('PENDING'):
                try:
                    raw_text = _read_document(doc.storage_uri, doc.source_type)
                    chunk_texts = _split_text(raw_text)
                    knowledge_db_interactor.save_chunks(
                        doc.document_id,
                        [{'index': i, 'text': t} for i, t in enumerate(chunk_texts)],
                    )
                    knowledge_db_interactor.update_document_status(doc.document_id, 'ACTIVE')
                    ingested += 1
                except Exception as doc_exc:
                    failed_docs.append({
                        'document_id': str(doc.document_id),
                        'error': str(doc_exc),
                    })

            # ---- remove DEPRECATED ---------------------------------------------
            for doc in knowledge_db_interactor.get_documents_by_status('DEPRECATED'):
                knowledge_db_interactor.delete_document(doc.document_id)
                deprecated_removed += 1

            knowledge_db_interactor.complete_job(job.job_id)

        except Exception as exc:
            knowledge_db_interactor.fail_job(job.job_id, str(exc))
            kb_ns.abort(500, f'Sync failed: {exc}')
        
        from src.llm_services import ai_controller
        ai_controller.reindex()

        return {
            'job_id': str(job.job_id),
            'ingested': ingested,
            'failed': len(failed_docs),
            'deprecated_removed': deprecated_removed,
            'errors': failed_docs,
        }, 200
