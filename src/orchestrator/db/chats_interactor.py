from __future__ import annotations

import uuid

from typing import Dict, List, Optional

from sqlalchemy import select, func, delete
from sqlalchemy.orm import selectinload



from .session import db_session, db_transaction
from .models.models import (
    ChatMessage,
    ChatSession,
    InteractionArtifact,
    InteractionRecord,
    PromptSnapshot,
    SpiceOutput,
    SpiceRefinement,
    ValidationReport,
    SystemArtifact,
)
from .user_interactor import UserRepository

class ChatsInteractionRepository:
    """Chat sessions, messages, spice outputs, validation, interaction links."""

    def create_session(
        self,
        user_id: Optional[uuid.UUID] = None,
        title: Optional[str] = None,
        guest_session_id: Optional[str | uuid.UUID] = None,
    ) -> ChatSession:
        user_uuid = UserRepository._to_uuid(user_id) if user_id else None
        guest_uuid = UserRepository._to_uuid(guest_session_id) if guest_session_id else None
        with db_transaction() as s:
            chat = ChatSession(user_id=user_uuid, title=title, guest_session_id=guest_uuid)
            s.add(chat)
            s.flush()
            return chat

    def claim_chat(self, session_id: uuid.UUID, user_id: uuid.UUID) -> None:
        """Guest-Chat -> User-Chat: sets user_id, deletes guest_session_id."""
        sid = UserRepository._to_uuid(session_id)
        uid = UserRepository._to_uuid(user_id)
        with db_transaction() as s:
            chat = s.get(ChatSession, sid)
            if chat is None:
                return
            chat.user_id = uid
            chat.guest_session_id = None
            chat.updated_at = func.now()
            s.flush()

    def get_active_sessions(
        self,
        user_id: uuid.UUID | None = None,
        guest_session_id: str | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> List[ChatSession]:
        user_uuid = UserRepository._to_uuid(user_id) if user_id else None
        guest_uuid = UserRepository._to_uuid(guest_session_id) if guest_session_id else None

        with db_session() as s:
            stmt = select(ChatSession).where(ChatSession.deleted_at.is_(None))
            if user_uuid is not None:
                stmt = stmt.where(ChatSession.user_id == user_uuid)
            elif guest_uuid is not None:
                stmt = stmt.where(ChatSession.user_id.is_(None), ChatSession.guest_session_id == guest_uuid)

            stmt = stmt.order_by(ChatSession.updated_at.desc()).limit(limit).offset(offset)
            return list(s.execute(stmt).scalars().all())

    def get_all_guest_sessions(self, guest_session_id: str) -> List[ChatSession]:
        """Return every active (non-deleted, unclaimed) session for a guest identity."""
        guest_uuid = UserRepository._to_uuid(guest_session_id)
        with db_session() as s:
            stmt = (
                select(ChatSession)
                .where(
                    ChatSession.deleted_at.is_(None),
                    ChatSession.user_id.is_(None),
                    ChatSession.guest_session_id == guest_uuid,
                )
            )
            return list(s.execute(stmt).scalars().all())

    def get_message_counts(self, session_ids: List[uuid.UUID]) -> Dict[uuid.UUID, int]:
        if not session_ids:
            return {}
        ids = [UserRepository._to_uuid(x) for x in session_ids]
        with db_session() as s:
            rows = s.execute(
                select(ChatMessage.session_id, func.count(ChatMessage.message_id))
                .where(ChatMessage.session_id.in_(ids))
                .group_by(ChatMessage.session_id)
            ).all()
        out = {sid: 0 for sid in ids}
        for sid, cnt in rows:
            out[sid] = int(cnt)
        return out

    def soft_delete_session(self, session_id: uuid.UUID) -> None:
        sid = UserRepository._to_uuid(session_id)
        with db_transaction() as s:
            chat = s.get(ChatSession, sid)
            if chat is None:
                return
            now = func.now()
            chat.deleted_at = now
            chat.updated_at = now
            s.flush()

    def hard_delete_session(self, session_id: uuid.UUID) -> None:
        """Permanently delete a session and all related data from the database."""
        import os
        sid = UserRepository._to_uuid(session_id)
        local_paths = []
        with db_transaction() as s:
            # Collect artifact IDs and storage paths before the cascade wipes the links
            rows = s.execute(
                select(InteractionArtifact.artifact_id, SystemArtifact.storage_uri)
                .join(InteractionRecord,
                    InteractionArtifact.interaction_id == InteractionRecord.interaction_id)
                .join(SystemArtifact,
                    SystemArtifact.artifact_id == InteractionArtifact.artifact_id)
                .where(InteractionRecord.session_id == sid)
            ).all()
            artifact_ids = [r[0] for r in rows]
            local_paths  = [r[1] for r in rows]

            # Deleting the session 
            chat = s.get(ChatSession, sid)
            if chat is None:
                return
            s.delete(chat)
            s.flush()

            # SystemArtifact  must be removed explicitly
            if artifact_ids:
                s.execute(
                    delete(SystemArtifact).where(
                        SystemArtifact.artifact_id.in_(artifact_ids)
                    )
                )
                s.flush()

        # remove local files
        for path in local_paths:
            try:
                os.remove(path)
            except FileNotFoundError:
                pass


    def get_session_by_id(self, session_id: uuid.UUID) -> ChatSession | None:
        sid = UserRepository._to_uuid(session_id)
        with db_session() as s:
            return s.get(ChatSession, sid)

    # ---------- Messages ----------

    def create_message(self, session_id: uuid.UUID, role: str, text: str) -> ChatMessage:
        """Generic message insert (used by the UI)."""
        sid = UserRepository._to_uuid(session_id)
        role = (role or "user").strip()
        text = (text or "").strip()
        if not text:
            raise ValueError("text is required")

        with db_transaction() as s:
            chat = s.get(ChatSession, sid)
            if chat is None:
                raise ValueError("chat session not found")

            msg = ChatMessage(session_id=sid, role=role, user_text=text)
            s.add(msg)
            chat.updated_at = func.now()
            s.flush()
            return msg

    def get_message_by_id(self, message_id: uuid.UUID) -> ChatMessage | None:
        mid = UserRepository._to_uuid(message_id)
        with db_session() as s:
            return s.get(ChatMessage, mid)

    def get_spice_by_interaction_id(self, interaction_id: str) -> Optional[str]:
        """Return the spice_text of the SpiceOutput linked to the given InteractionRecord, or None."""
        iid = UserRepository._to_uuid(interaction_id)
        with db_session() as s:
            record = s.get(InteractionRecord, iid)
            if record is None or record.spice_id is None:
                return None
            spice = s.get(SpiceOutput, record.spice_id)
            return spice.spice_text if spice else None

    def update_message_text(self, message_id: uuid.UUID, text: str) -> None:
        mid = UserRepository._to_uuid(message_id)
        text = (text or "").strip()
        if not text:
            raise ValueError("text is required")
        with db_transaction() as s:
            msg = s.get(ChatMessage, mid)
            if msg is None:
                return
            msg.user_text = text
            s.flush()

    def delete_messages_after(self, session_id: uuid.UUID, message_id: uuid.UUID) -> None:
        """Deletes all messages AFTER message_id in the same session (incl. outputs via FK-CASCADE)."""
        sid = UserRepository._to_uuid(session_id)
        mid = UserRepository._to_uuid(message_id)
        with db_transaction() as s:
            anchor = s.get(ChatMessage, mid)
            if anchor is None:
                return
            s.execute(
                delete(ChatMessage).where(
                    ChatMessage.session_id == sid,
                    ChatMessage.created_at > anchor.created_at,
                )
            )
            chat = s.get(ChatSession, sid)
            if chat is not None:
                chat.updated_at = func.now()
            s.flush()

    def delete_message(self, message_id: uuid.UUID) -> None:
        import os
        mid = UserRepository._to_uuid(message_id)
        local_paths = []
        with db_transaction() as s:
            msg = s.get(ChatMessage, mid)
            if msg is None:
                return

            # Collect artifact IDs and storage paths 
            rows = s.execute(
                select(InteractionArtifact.artifact_id, SystemArtifact.storage_uri)
                .join(InteractionRecord,
                    InteractionArtifact.interaction_id == InteractionRecord.interaction_id)
                .join(SystemArtifact,
                    SystemArtifact.artifact_id == InteractionArtifact.artifact_id)
                .where(InteractionRecord.message_id == mid)
            ).all()
            artifact_ids = [r[0] for r in rows]
            local_paths  = [r[1] for r in rows]

            s.delete(msg)
            s.flush()

            #  must be removed explicitly
            if artifact_ids:
                s.execute(
                    delete(SystemArtifact).where(
                        SystemArtifact.artifact_id.in_(artifact_ids)
                    )
                )
                s.flush()

        # remove local files
        for path in local_paths:
            try:
                os.remove(path)
            except FileNotFoundError:
                pass

    # ---------- History ----------
    def get_history(self, session_id: uuid.UUID, limit: int, before_id: Optional[str]) -> List[ChatMessage]:
        """Messages DESC, optional cursor before_id; incl. spice_outputs + artifacts eager-loaded."""
        sid = UserRepository._to_uuid(session_id)
        with db_session() as s:
            stmt = select(ChatMessage).where(ChatMessage.session_id == sid)

            if before_id:
                bid = UserRepository._to_uuid(before_id)
                anchor = s.get(ChatMessage, bid)
                if anchor is not None:
                    stmt = stmt.where(ChatMessage.created_at < anchor.created_at)

            stmt = (
                stmt.order_by(ChatMessage.created_at.desc())
                .limit(limit)
                .options(
                    selectinload(ChatMessage.spice_outputs),
                    selectinload(ChatMessage.interactions)
                        .selectinload(InteractionRecord.artifacts)
                        .selectinload(InteractionArtifact.artifact),
                )
            )
            return list(s.execute(stmt).scalars().all())

    # ---------- Spice / Validation / Prompt / Refinement ----------
    def create_spice_output(self, message_id: uuid.UUID, spice_text: str, status: str = "GENERATED") -> SpiceOutput:
        mid = UserRepository._to_uuid(message_id)
        with db_transaction() as s:
            spice = SpiceOutput(message_id=mid, spice_text=spice_text, status=status)
            s.add(spice)
            s.flush()
            return spice

    def log_validation_result(self, spice_id: uuid.UUID, is_valid: bool, simulator_output: str) -> ValidationReport:
        spid = UserRepository._to_uuid(spice_id)
        with db_transaction() as s:
            rep = ValidationReport(spice_id=spid, is_valid=bool(is_valid), simulator_output=simulator_output or "")
            s.add(rep)
            s.flush()
            return rep

    def snapshot_prompt(self, spice_id: uuid.UUID, prompt_text: str) -> PromptSnapshot:
        spid = UserRepository._to_uuid(spice_id)
        with db_transaction() as s:
            snap = PromptSnapshot(spice_id=spid, prompt_text=prompt_text)
            s.add(snap)
            s.flush()
            return snap

    def refine_spice(self, base_spice_id: uuid.UUID, new_spice_id: uuid.UUID, instructions: str) -> SpiceRefinement:
        base_id = UserRepository._to_uuid(base_spice_id)
        new_id = UserRepository._to_uuid(new_spice_id)
        with db_transaction() as s:
            ref = SpiceRefinement(base_spice_id=base_id, new_spice_id=new_id, instruction_text=instructions)
            s.add(ref)
            s.flush()
            return ref

    # ---------- Interaction / Artifacts ----------
    def log_interaction(
        self,
        session_id: uuid.UUID,
        message_id: uuid.UUID,
        spice_id: Optional[uuid.UUID] = None,
        artifact_id: Optional[uuid.UUID] = None,
    ) -> InteractionRecord:
        sid = UserRepository._to_uuid(session_id)
        mid = UserRepository._to_uuid(message_id)
        spid = UserRepository._to_uuid(spice_id) if spice_id else None
        aid = UserRepository._to_uuid(artifact_id) if artifact_id else None
        with db_transaction() as s:
            rec = InteractionRecord(session_id=sid, message_id=mid, spice_id=spid, schematic_artifact_id=aid)
            s.add(rec)
            s.flush()
            return rec

    def link_artifact_to_interaction(self, interaction_id: uuid.UUID, artifact_id: uuid.UUID, purpose: str) -> None:
        iid = UserRepository._to_uuid(interaction_id)
        aid = UserRepository._to_uuid(artifact_id)
        with db_transaction() as s:
            link = InteractionArtifact(interaction_id=iid, artifact_id=aid, purpose=purpose)
            s.add(link)
            s.flush()
