from __future__ import annotations

import uuid
from typing import Optional
from datetime import datetime

from flask_login import UserMixin
from sqlalchemy import (
    Text, Boolean, BigInteger, Integer, DateTime, ForeignKey,
    UniqueConstraint, CheckConstraint, Index, func
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID, JSONB, CITEXT

from .base import Base


class UserAccount(Base, UserMixin):  
    __tablename__ = "user_account"

    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    username: Mapped[Optional[str]] = mapped_column(CITEXT, nullable=True, unique=True)
    profile_image_path: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    email: Mapped[str] = mapped_column(CITEXT, nullable=False, unique=True)
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)
    role: Mapped[str] = mapped_column(Text, nullable=False, server_default="user")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    last_login_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)

    is_activated: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")

    preference: Mapped["UserPreference"] = relationship(back_populates="user", uselist=False, cascade="all, delete-orphan")
    reset_tokens: Mapped[list["ResetToken"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    verification_tokens: Mapped[list["EmailVerificationToken"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    chat_sessions: Mapped[list["ChatSession"]] = relationship(back_populates="user")

    def get_id(self):
        return str(self.user_id)


class UserPreference(Base):
    __tablename__ = "user_preference"

    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("user_account.user_id", ondelete="CASCADE"), primary_key=True)
    theme: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    llm_model: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    settings_json: Mapped[dict] = mapped_column(JSONB, nullable=False, server_default="{}")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

    user: Mapped["UserAccount"] = relationship(back_populates="preference")


class ResetToken(Base):
    __tablename__ = "reset_token"

    token_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("user_account.user_id", ondelete="CASCADE"), nullable=False)
    token_hash: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    used_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)

    user: Mapped["UserAccount"] = relationship(back_populates="reset_tokens")

    __table_args__ = (
        Index("reset_token_user_id_idx", "user_id"),
        Index("reset_token_expires_at_idx", "expires_at"),
    )


class EmailVerificationToken(Base):
    __tablename__ = "email_verification_token"

    token_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("user_account.user_id", ondelete="CASCADE"), nullable=False)
    token_hash: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    used_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

    user: Mapped["UserAccount"] = relationship(back_populates="verification_tokens")

    __table_args__ = (
        Index("email_verification_token_user_id_idx", "user_id"),
        Index("email_verification_token_expires_at_idx", "expires_at"),
    )


class ChatSession(Base):
    __tablename__ = "chat_session"

    session_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("user_account.user_id", ondelete="SET NULL"), nullable=True)
    title: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

    deleted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    guest_session_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), nullable=True)

    user: Mapped["UserAccount | None"] = relationship(back_populates="chat_sessions")
    
    messages: Mapped[list["ChatMessage"]] = relationship(back_populates="session", cascade="all, delete-orphan")
    interactions: Mapped[list["InteractionRecord"]] = relationship(back_populates="session", cascade="all, delete-orphan")

    __table_args__ = (
        Index("chat_session_user_not_deleted_idx", "user_id", postgresql_where=(deleted_at.is_(None))),
    )

    @property
    def is_anonymous(self) -> bool:
        return self.user_id is None and self.guest_session_id is not None



class ChatMessage(Base):
    __tablename__ = "chat_message"

    message_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("chat_session.session_id", ondelete="CASCADE"), nullable=False)
    role: Mapped[str] = mapped_column(Text, nullable=False, server_default="user")
    user_text: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

    session: Mapped["ChatSession"] = relationship(back_populates="messages")
    spice_outputs: Mapped[list["SpiceOutput"]] = relationship(back_populates="message", cascade="all, delete-orphan")
    interactions: Mapped[list["InteractionRecord"]] = relationship(back_populates="message", cascade="all, delete-orphan")

    __table_args__ = (
        Index("chat_message_session_created_idx", "session_id", "created_at"),
    )


class SystemArtifact(Base):
    __tablename__ = "system_artifact"

    artifact_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    artifact_type: Mapped[str] = mapped_column(Text, nullable=False)
    mime_type: Mapped[str] = mapped_column(Text, nullable=False)
    storage_uri: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    sha256: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

    interaction_links: Mapped[list["InteractionArtifact"]] = relationship(back_populates="artifact", cascade="all, delete-orphan")


class SpiceOutput(Base):
    __tablename__ = "spice_output"

    spice_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    message_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("chat_message.message_id", ondelete="CASCADE"), nullable=False)
    spice_text: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

    message: Mapped["ChatMessage"] = relationship(back_populates="spice_outputs")
    validation_reports: Mapped[list["ValidationReport"]] = relationship(back_populates="spice", cascade="all, delete-orphan")
    prompt_snapshots: Mapped[list["PromptSnapshot"]] = relationship(back_populates="spice", cascade="all, delete-orphan")

    __table_args__ = (
        Index("spice_output_message_id_idx", "message_id"),
        Index("spice_output_created_at_idx", "created_at"),
    )


class ValidationReport(Base):
    __tablename__ = "validation_report"

    report_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    spice_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("spice_output.spice_id", ondelete="CASCADE"), nullable=False)
    is_valid: Mapped[bool] = mapped_column(Boolean, nullable=False)
    simulator_output: Mapped[str] = mapped_column(Text, nullable=False, server_default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

    spice: Mapped["SpiceOutput"] = relationship(back_populates="validation_reports")

    __table_args__ = (
        Index("validation_report_spice_id_idx", "spice_id"),
        Index("validation_report_spice_created_idx", "spice_id", "created_at", postgresql_ops={"created_at": "DESC"}),
    )


class InteractionRecord(Base):
    __tablename__ = "interaction_record"

    interaction_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("chat_session.session_id", ondelete="CASCADE"), nullable=False)
    message_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("chat_message.message_id", ondelete="CASCADE"), nullable=False)
    spice_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("spice_output.spice_id", ondelete="SET NULL"), nullable=True)
    schematic_artifact_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("system_artifact.artifact_id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

    session: Mapped["ChatSession"] = relationship(back_populates="interactions")
    message: Mapped["ChatMessage"] = relationship(back_populates="interactions")

    artifacts: Mapped[list["InteractionArtifact"]] = relationship(back_populates="interaction", cascade="all, delete-orphan")

    __table_args__ = (
        Index("interaction_record_session_created_idx", "session_id", "created_at"),
        Index("interaction_record_message_id_idx", "message_id"),
        Index("interaction_record_spice_id_idx", "spice_id"),
    )


class InteractionArtifact(Base):
    __tablename__ = "interaction_artifact"

    interaction_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("interaction_record.interaction_id", ondelete="CASCADE"), primary_key=True)
    artifact_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("system_artifact.artifact_id", ondelete="CASCADE"), primary_key=True)
    purpose: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    interaction: Mapped["InteractionRecord"] = relationship(back_populates="artifacts")
    artifact: Mapped["SystemArtifact"] = relationship(back_populates="interaction_links")


class PromptSnapshot(Base):
    __tablename__ = "prompt_snapshot"

    snapshot_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    spice_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("spice_output.spice_id", ondelete="CASCADE"), nullable=False)
    prompt_text: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

    spice: Mapped["SpiceOutput"] = relationship(back_populates="prompt_snapshots")

    __table_args__ = (
        Index("prompt_snapshot_spice_id_idx", "spice_id"),
    )


class SpiceRefinement(Base):
    __tablename__ = "spice_refinement"

    refinement_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    new_spice_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("spice_output.spice_id", ondelete="CASCADE"), nullable=False)
    base_spice_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("spice_output.spice_id", ondelete="CASCADE"), nullable=True)
    instruction_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

    __table_args__ = (
        CheckConstraint("new_spice_id <> base_spice_id", name="spice_refinement_no_self_ref"),
        Index("spice_refinement_new_spice_id_idx", "new_spice_id"),
        Index("spice_refinement_base_spice_id_idx", "base_spice_id"),
    )


class KbDocument(Base):
    __tablename__ = "kb_document"

    document_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    source_type: Mapped[str] = mapped_column(Text, nullable=False)  # 'PDF','MD','TXT'
    storage_uri: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default="PENDING")  # 'PENDING','ACTIVE','DEPRECATED'
    sha256: Mapped[str] = mapped_column(Text, nullable=False)
    uploaded_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("user_account.user_id", ondelete="RESTRICT"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

    __table_args__ = (
        UniqueConstraint("uploaded_by", "sha256", name="kb_document_user_sha256_unique"),
        Index("kb_document_uploaded_by_idx", "uploaded_by"),
        Index("kb_document_status_idx", "status"),
        Index("kb_document_created_at_idx", "created_at"),
    )


class KbChunk(Base):
    __tablename__ = "kb_chunk"

    chunk_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    document_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("kb_document.document_id", ondelete="CASCADE"), nullable=False)
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)
    chunk_text: Mapped[str] = mapped_column(Text, nullable=False)
    metadata_json: Mapped[dict] = mapped_column(JSONB, nullable=False, server_default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

    __table_args__ = (
        UniqueConstraint("document_id", "chunk_index", name="kb_chunk_doc_index_unique"),
        Index("kb_chunk_document_idx", "document_id"),
        Index("kb_chunk_created_at_idx", "created_at"),
    )


class KbVectorMap(Base):
    __tablename__ = "kb_vector_map"

    chunk_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("kb_chunk.chunk_id", ondelete="CASCADE"), primary_key=True)
    chroma_id: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    embedding_model: Mapped[str] = mapped_column(Text, nullable=False)
    embedded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

    __table_args__ = (
        Index("kb_vector_map_embedding_model_idx", "embedding_model"),
        Index("kb_vector_map_embedded_at_idx", "embedded_at"),
    )


class KbIndexJob(Base):
    __tablename__ = "kb_index_job"

    job_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    triggered_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("user_account.user_id", ondelete="RESTRICT"), nullable=False)
    job_type: Mapped[str] = mapped_column(Text, nullable=False)     # 'INGEST','SYNC'
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default="RUNNING")  # 'RUNNING','DONE','FAILED'
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    finished_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    error_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    __table_args__ = (
        Index("kb_index_job_triggered_by_idx", "triggered_by"),
        Index("kb_index_job_status_idx", "status"),
        Index("kb_index_job_started_at_idx", "started_at"),
    )


class LlmApiKey(Base):
    __tablename__ = "llm_api_key"

    provider: Mapped[str] = mapped_column(Text, primary_key=True)
    api_key: Mapped[str] = mapped_column(Text, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
