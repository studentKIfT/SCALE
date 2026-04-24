from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from src.orchestrator.db.session import db_session
from src.orchestrator.db.models.models import ChatSession
from src.orchestrator.db.chats_interactor import ChatsInteractionRepository


def cleanup_guests(hours: int = 24, batch: int = 200) -> int:
    cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)

    with db_session() as s:
        session_ids = list(
            s.execute(
                select(ChatSession.session_id).where(
                    ChatSession.user_id.is_(None),
                    ChatSession.guest_session_id.is_not(None),
                    ChatSession.created_at < cutoff,
                ).order_by(ChatSession.created_at.asc()).limit(batch)
            ).scalars().all()
        )

    repo = ChatsInteractionRepository()
    for sid in session_ids:
        repo.hard_delete_session(sid)

    return len(session_ids)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--hours", type=int, default=24)
    p.add_argument("--batch", type=int, default=200)
    args = p.parse_args()

    n = cleanup_guests(hours=args.hours, batch=args.batch)
    print(f"Deleted {n} old guest sessions")


if __name__ == "__main__":
    main()