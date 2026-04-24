from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, select

from src.orchestrator.db.session import db_transaction
from src.orchestrator.db.models.models import ResetToken


def cleanup_reset_tokens(hours: int = 1, batch: int = 500) -> int:
    cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)

    with db_transaction() as s:
        subq = (
            select(ResetToken.token_id)
            .where(
                ResetToken.used_at.is_(None),
                ResetToken.created_at < cutoff,
            )
            .order_by(ResetToken.created_at.asc())
            .limit(batch)
            .subquery()
        )

        stmt = delete(ResetToken).where(
            ResetToken.token_id.in_(select(subq.c.token_id))
        )
        res = s.execute(stmt)
        return int(res.rowcount or 0)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--hours", type=int, default=1)
    p.add_argument("--batch", type=int, default=500)
    args = p.parse_args()

    n = cleanup_reset_tokens(hours=args.hours, batch=args.batch)
    print(f"Deleted {n} unused reset tokens older than {args.hours}h")


if __name__ == "__main__":
    main()