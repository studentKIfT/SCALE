from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from src.orchestrator.db.session import db_session, db_transaction
from src.orchestrator.db.models.models import UserAccount, ChatSession
from src.orchestrator.db.chats_interactor import ChatsInteractionRepository


def cleanup_unactivated_users(hours: int = 1, batch: int = 200) -> int:
    cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)

    with db_session() as s:
        user_ids = list(
            s.execute(
                select(UserAccount.user_id)
                .where(
                    UserAccount.is_activated.is_(False),
                    UserAccount.created_at < cutoff,
                )
                .order_by(UserAccount.created_at.asc())
                .limit(batch)
            )
            .scalars()
            .all()
        )

    repo = ChatsInteractionRepository()
    deleted = 0

    for uid in user_ids:
        with db_session() as s:
            session_ids = list(
                s.execute(
                    select(ChatSession.session_id).where(ChatSession.user_id == uid)
                )
                .scalars()
                .all()
            )
        for sid in session_ids:
            repo.hard_delete_session(sid)

        try:
            with db_transaction() as s:
                user = s.get(UserAccount, uid)
                if user is None:
                    continue

                if user.is_activated:
                    continue
                if user.created_at is not None and user.created_at >= cutoff:
                    continue

                s.delete(user)
                s.flush()

            deleted += 1

        except IntegrityError:
            continue

    return deleted


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--hours", type=int, default=1)
    p.add_argument("--batch", type=int, default=200)
    args = p.parse_args()

    n = cleanup_unactivated_users(hours=args.hours, batch=args.batch)
    print(f"Deleted {n} unactivated users older than {args.hours}h")


if __name__ == "__main__":
    main()