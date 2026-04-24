from sqlalchemy.exc import IntegrityError

from src.orchestrator.db.session import db_transaction
from src.orchestrator.db.models.models import ChatSession, ChatMessage, SpiceOutput, InteractionRecord
from src.orchestrator.service.errors import NotFound, Validation, Conflict


def create_chat_session(user_id, title=None):
    if title is not None and not str(title).strip():
        raise Validation("title must not be blank")

    with db_transaction() as s:
        sess = ChatSession(user_id=user_id, title=title)
        s.add(sess)
        s.flush()
        return sess.session_id


def add_message(session_id, role: str, user_text: str):
    role = (role or "").strip()
    user_text = (user_text or "").strip()

    if role not in ("user", "system"):
        raise Validation("role must be 'user' or 'system'")
    if not user_text:
        raise Validation("user_text is required")

    with db_transaction() as s:
        sess = s.get(ChatSession, session_id)
        if sess is None:
            raise NotFound("chat_session not found")

        msg = ChatMessage(session_id=session_id, role=role, user_text=user_text)
        s.add(msg)
        s.flush()
        return msg.message_id


def create_spice_output(message_id, spice_text: str, status: str):
    spice_text = (spice_text or "").strip()
    status = (status or "").strip()
    if not spice_text:
        raise Validation("spice_text is required")
    if not status:
        raise Validation("status is required")

    with db_transaction() as s:
        msg = s.get(ChatMessage, message_id)
        if msg is None:
            raise NotFound("chat_message not found")

        out = SpiceOutput(message_id=message_id, spice_text=spice_text, status=status)
        s.add(out)
        s.flush()
        return out.spice_id


def create_interaction(session_id, message_id, spice_id=None, schematic_artifact_id=None):
    with db_transaction() as s:
        inter = InteractionRecord(
            session_id=session_id,
            message_id=message_id,
            spice_id=spice_id,
            schematic_artifact_id=schematic_artifact_id,
        )
        s.add(inter)
        try:
            s.flush()
        except IntegrityError:
            raise Conflict("FK/constraint violated while creating interaction")
        return inter.interaction_id
