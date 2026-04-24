import hashlib
import os
import uuid
from pathlib import Path

from flask import request, send_file
from flask_jwt_extended import jwt_required, get_jwt, get_jwt_identity
from flask_restx import Namespace, Resource
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from werkzeug.datastructures import FileStorage

from src.orchestrator.db.session import db_session
from src.orchestrator.db.models.models import SystemArtifact, KbDocument
from src.orchestrator.db import knowledge_db_interactor

uploads_ns = Namespace('files', description='File upload and download')

_artifact_parser = uploads_ns.parser()
_artifact_parser.add_argument('file', location='files', type=FileStorage, required=True, help='File to upload')
_artifact_parser.add_argument('artifact_type', location='form', type=str, required=False, help='Artifact type (default: GENERIC)')

_kb_parser = uploads_ns.parser()
_kb_parser.add_argument('file', location='files', type=FileStorage, required=True, help='PDF, MD, or TXT file to upload')

# Anchor base directories to the project root (4 levels up from this file:
# api/ → orchestrator/ → src/ → project root) so paths are always absolute
# regardless of the working directory Flask is started from.
# Override via env vars for Docker bind-mounts.
_PROJECT_ROOT = Path(__file__).parent.parent.parent.parent
ARTIFACTS_DIR = Path(os.environ.get('ARTIFACTS_DIR', str(_PROJECT_ROOT / 'data' / 'artifacts')))
KB_DIR        = Path(os.environ.get('KB_DIR',        str(_PROJECT_ROOT / 'data' / 'knowledgebase')))


def _require_admin():
    if get_jwt().get('role') != 'admin':
        uploads_ns.abort(403, 'Admin access required')


def _resolve_path(storage_uri: str) -> Path:
    """Strip the file:// prefix if present and return a Path object."""
    if storage_uri.startswith('file://'):
        return Path(storage_uri[len('file://'):])
    return Path(storage_uri)


# ============================================================================
# ARTIFACTS — download / upload
# ============================================================================

@uploads_ns.route('artifacts/<string:artifact_id>')
@uploads_ns.param('artifact_id', 'System artifact UUID')
class ArtifactDownload(Resource):

    @uploads_ns.doc('download_artifact', security='BearerDev')
    @uploads_ns.response(200, 'File stream')
    @uploads_ns.response(400, 'Invalid UUID')
    @uploads_ns.response(404, 'Artifact not found')
    # @jwt_required()
    def get(self, artifact_id):
        """Download a system artifact by its ID."""
        try:
            aid = uuid.UUID(artifact_id)
        except ValueError:
            uploads_ns.abort(400, 'Invalid artifact_id — must be a UUID')

        with db_session() as s:
            artifact = s.get(SystemArtifact, aid)
            if artifact is None:
                uploads_ns.abort(404, 'Artifact not found')
            path     = _resolve_path(artifact.storage_uri)
            mime     = artifact.mime_type
            filename = path.name

        if not path.exists():
            uploads_ns.abort(404, 'File record exists but the file is missing from disk')

        as_attachment = not (mime or "").startswith("image/")
        return send_file(path.resolve(), mimetype=mime, as_attachment=as_attachment, download_name=filename)




# ============================================================================
# KB DOCUMENTS — download / upload
# ============================================================================

@uploads_ns.route('kb/<string:document_id>')
@uploads_ns.param('document_id', 'KB document UUID')
class KbDocumentDownload(Resource):

    @uploads_ns.doc('download_kb_document', security='BearerDev')
    @uploads_ns.response(200, 'File stream')
    @uploads_ns.response(400, 'Invalid UUID')
    @uploads_ns.response(403, 'Admin access required')
    @uploads_ns.response(404, 'Document not found')
    @jwt_required()
    def get(self, document_id):
        """Download a KB document file by its ID (admin only)."""
        _require_admin()

        try:
            did = uuid.UUID(document_id)
        except ValueError:
            uploads_ns.abort(400, 'Invalid document_id — must be a UUID')

        with db_session() as s:
            doc = s.get(KbDocument, did)
            if doc is None:
                uploads_ns.abort(404, 'Document not found')
            path = _resolve_path(doc.storage_uri)
            name = doc.name

        if not path.exists():
            uploads_ns.abort(404, 'Document record exists but the file is missing from disk')

        return send_file(path.resolve(), as_attachment=True, download_name=name)


@uploads_ns.route('kb')
class KbDocumentUpload(Resource):

    @uploads_ns.doc(
        'upload_kb_document',
        security='BearerDev',
        description=(
            'Multipart **form-data** upload (admin only).<br>'
            'Field: `file` (required, must be **PDF**, **MD**, or **TXT**).<br>'
            'The document is saved to disk and registered as **PENDING**. '
            'Call `POST /kb/sync` afterward to ingest it.'
        ),
    )
    @uploads_ns.expect(_kb_parser)
    @uploads_ns.response(201, 'Document saved and registered as PENDING')
    @uploads_ns.response(400, 'Missing file or unsupported type')
    @uploads_ns.response(403, 'Admin access required')
    @uploads_ns.response(409, 'Duplicate document')
    @jwt_required()
    def post(self):
        """Upload a KB document (admin only, multipart/form-data). Registers as PENDING."""
        _require_admin()

        if 'file' not in request.files or not request.files['file'].filename:
            uploads_ns.abort(400, 'A `file` field is required')

        f   = request.files['file']
        ext = f.filename.rsplit('.', 1)[-1].upper() if '.' in f.filename else ''
        if ext not in ('PDF', 'MD', 'TXT'):
            uploads_ns.abort(400, 'Unsupported file type — must be PDF, MD, or TXT')

        data   = f.read()
        sha256 = hashlib.sha256(data).hexdigest()

        KB_DIR.mkdir(parents=True, exist_ok=True)
        filename = f"{f.filename}"
        dest     = KB_DIR / filename

        if dest.exists():
            expected_uri = f"file://{dest.resolve()}"
            with db_session() as s:
                db_record = s.execute(
                    select(KbDocument).where(KbDocument.storage_uri == expected_uri)
                ).scalars().first()
            if db_record is not None:
                uploads_ns.abort(409, 'A document with this filename is already registered')
            # File exists locally but has no DB record — orphaned file, remove it
            dest.unlink()

        dest.write_bytes(data)
        storage_uri = f"file://{dest.resolve()}"

        try:
            doc = knowledge_db_interactor.create_document_record(
                name=f.filename,
                source_type=ext,
                storage_uri=storage_uri,
                uploaded_by=get_jwt_identity(),
                sha256=sha256,
            )
        except ValueError as exc:
            dest.unlink(missing_ok=True)
            uploads_ns.abort(400, str(exc))
        except IntegrityError:
            dest.unlink(missing_ok=True)
            uploads_ns.abort(409, 'A document with this sha256 already exists for this user')

        return {
            'document_id': str(doc.document_id),
            'name':        doc.name,
            'source_type': doc.source_type,
            'storage_uri': doc.storage_uri,
            'status':      doc.status,
            'sha256':      doc.sha256,
        }, 201
