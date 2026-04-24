from __future__ import annotations

import uuid
from flask import Blueprint, request, jsonify
from sqlalchemy.exc import IntegrityError

from src.orchestrator.db.ping import ping_db
from src.orchestrator.db import chat_db_interactor

bp = Blueprint("api", __name__)


def _maybe_uuid(val):
    if val is None:
        return None
    if isinstance(val, uuid.UUID):
        return val
    if isinstance(val, str):
        v = val.strip()
        if v.startswith("guest_"):
            v = v[len("guest_") :]
        return uuid.UUID(v)
    raise ValueError("Invalid UUID value")


@bp.get("/health")
def health():
    ok = ping_db()
    return jsonify({"status": "ok" if ok else "db_down"}), (200 if ok else 503)


@bp.post("/interactions")
def create_interaction_endpoint():
    data = request.get_json(force=True) or {}

    try:
        # Input
        session_id = _maybe_uuid(data.get("session_id"))
        user_id = _maybe_uuid(data.get("user_id"))
        guest_session_id = _maybe_uuid(data.get("guest_session_id"))
        title = data.get("title") or "New chat"
        user_text = (data.get("user_text") or "").strip()

        spice_text = data.get("spice_text")
        spice_status = (data.get("spice_status") or "GENERATED").strip()

        if not user_text:
            return jsonify({"error": "Missing field: user_text"}), 400

        # 1) Session (reuse or create)
        if session_id is None:
            if user_id is None and guest_session_id is None:
                return jsonify({"error": "Provide either user_id, guest_session_id or session_id"}), 400

            chat = chat_db_interactor.create_session(
                user_id=user_id,
                guest_session_id=guest_session_id,
                title=title,
            )
            session_id = chat.session_id

        # 2) Message
        msg = chat_db_interactor.create_message(session_id=session_id, role="user", text=user_text)

        # 3) Optional Spice
        spice_id = None
        if spice_text is not None and str(spice_text).strip():
            spice = chat_db_interactor.create_spice_output(
                message_id=msg.message_id,
                spice_text=str(spice_text),
                status=spice_status,
            )
            spice_id = spice.spice_id

        # 4) Interaction record
        inter = chat_db_interactor.log_interaction(
            session_id=session_id,
            message_id=msg.message_id,
            spice_id=spice_id,
        )

        return (
            jsonify(
                {
                    "interaction_id": str(inter.interaction_id),
                    "session_id": str(session_id),
                    "message_id": str(msg.message_id),
                    "spice_id": str(spice_id) if spice_id else None,
                }
            ),
            201,
        )

    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except IntegrityError:
        return jsonify({"error": "DB constraint violated"}), 409
    except Exception:
        return jsonify({"error": "internal error"}), 500
