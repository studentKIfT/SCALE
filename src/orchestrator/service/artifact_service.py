from sqlalchemy.exc import IntegrityError
from sqlalchemy import select

from src.orchestrator.db.session import db_transaction
from src.orchestrator.db.models.models import SystemArtifact, InteractionArtifact, InteractionRecord
from src.orchestrator.service.errors import Validation, NotFound, Conflict


def create_system_artifact(artifact_type: str, mime_type: str, storage_uri: str, sha256: str, size_bytes: int):
    """
    INSERT in system_artifact.
    UNIQUE: storage_uri, sha256
    """
    artifact_type = (artifact_type or "").strip()
    mime_type = (mime_type or "").strip()
    storage_uri = (storage_uri or "").strip()
    sha256 = (sha256 or "").strip()

    if not artifact_type or not mime_type or not storage_uri or not sha256:
        raise Validation("artifact_type, mime_type, storage_uri, sha256 are required")
    if size_bytes is None or int(size_bytes) < 0:
        raise Validation("size_bytes must be >= 0")

    with db_transaction() as s:
        art = SystemArtifact(
            artifact_type=artifact_type,
            mime_type=mime_type,
            storage_uri=storage_uri,
            sha256=sha256,
            size_bytes=int(size_bytes),
        )
        s.add(art)
        try:
            s.flush()
        except IntegrityError:
            raise Conflict("artifact with same storage_uri or sha256 already exists")

        return art.artifact_id


def get_or_create_system_artifact(
    artifact_type: str, mime_type: str, storage_uri: str, sha256: str, size_bytes: int
):
    """
    Return the artifact_id for the given storage_uri, creating a new row if it
    doesn't exist yet or updating sha256/size_bytes when the file has changed
    (same path, new content — happens when a schematic is regenerated in place).
    """
    artifact_type = (artifact_type or "").strip()
    mime_type = (mime_type or "").strip()
    storage_uri = (storage_uri or "").strip()
    sha256 = (sha256 or "").strip()

    if not artifact_type or not mime_type or not storage_uri or not sha256:
        raise Validation("artifact_type, mime_type, storage_uri, sha256 are required")
    if size_bytes is None or int(size_bytes) < 0:
        raise Validation("size_bytes must be >= 0")

    with db_transaction() as s:
        existing = s.execute(
            select(SystemArtifact).where(SystemArtifact.storage_uri == storage_uri)
        ).scalars().first()

        if existing is not None:
            # Update in-place when the file was regenerated
            existing.sha256 = sha256
            existing.size_bytes = int(size_bytes)
            existing.artifact_type = artifact_type
            existing.mime_type = mime_type
            s.flush()
            return existing.artifact_id

        art = SystemArtifact(
            artifact_type=artifact_type,
            mime_type=mime_type,
            storage_uri=storage_uri,
            sha256=sha256,
            size_bytes=int(size_bytes),
        )
        s.add(art)
        s.flush()
        return art.artifact_id


def attach_artifact_to_interaction(interaction_id, artifact_id, purpose=None):
    """
    INSERT in interaction_artifact (composite PK: interaction_id + artifact_id).
    """
    with db_transaction() as s:
        # optional: перевірити що interaction існує
        inter = s.get(InteractionRecord, interaction_id)
        if inter is None:
            raise NotFound("interaction not found")

        link = InteractionArtifact(
            interaction_id=interaction_id,
            artifact_id=artifact_id,
            purpose=purpose,
        )
        s.add(link)
        try:
            s.flush()
        except IntegrityError:
            raise Conflict("link already exists or FK invalid")

        return True


def update_artifact_purpose(interaction_id, artifact_id, purpose):
    """
    UPDATE in interaction_artifact by composite PK.
    """
    with db_transaction() as s:
        link = s.get(InteractionArtifact, (interaction_id, artifact_id))
        if link is None:
            raise NotFound("interaction_artifact link not found")

        link.purpose = purpose
        return True


def detach_artifact_from_interaction(interaction_id, artifact_id):
    """
    DELETE from interaction_artifact.
    """
    with db_transaction() as s:
        link = s.get(InteractionArtifact, (interaction_id, artifact_id))
        if link is None:
            return False
        s.delete(link)
        return True
