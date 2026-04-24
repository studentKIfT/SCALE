from __future__ import annotations

from sqlalchemy import text


def test_cleanup_unactivated_users_deletes_old_unactivated_accounts(user_repo, db_engine):
    from src.orchestrator.maintenance.cleanup_unactivated_users import cleanup_unactivated_users

    user = user_repo.create_user(
        email="old-unactivated@example.com",
        username="old_unactivated",
        password_hash="hashed-password",
    )

    with db_engine.begin() as conn:
        conn.execute(
            text(
                """
                UPDATE user_account
                SET created_at = now() - interval '2 hours'
                WHERE user_id = :user_id
                """
            ),
            {"user_id": str(user.user_id)},
        )

    deleted_count = cleanup_unactivated_users(hours=1, batch=200)

    assert deleted_count == 1
    assert user_repo.get_query(email="old-unactivated@example.com") is None


def test_cleanup_guests_deletes_old_guest_sessions(chat_repo, db_engine):
    from src.orchestrator.maintenance.cleanup_guests import cleanup_guests

    chat = chat_repo.create_session(
        title="Old guest chat",
        guest_session_id="guest_11111111-1111-1111-1111-111111111111",
    )

    with db_engine.begin() as conn:
        conn.execute(
            text(
                """
                UPDATE chat_session
                SET created_at = now() - interval '25 hours',
                    updated_at = now() - interval '25 hours'
                WHERE session_id = :session_id
                """
            ),
            {"session_id": str(chat.session_id)},
        )

    deleted_count = cleanup_guests(hours=24, batch=200)

    assert deleted_count == 1

    with db_engine.begin() as conn:
        row = conn.execute(
            text("SELECT session_id FROM chat_session WHERE session_id = :session_id"),
            {"session_id": str(chat.session_id)},
        ).fetchone()

    assert row is None


def test_cleanup_reset_tokens_deletes_old_unused_tokens(user_repo, db_engine):
    from src.orchestrator.maintenance.cleanup_reset_tokens import cleanup_reset_tokens

    user = user_repo.create_user(
        email="reset@example.com",
        username="reset_user",
        password_hash="hashed-password",
    )
    user_repo.activate_user(user.user_id)
    code = user_repo.create_reset_token(user.user_id)
    assert code.isdigit()
    assert len(code) == 6

    with db_engine.begin() as conn:
        conn.execute(
            text(
                """
                UPDATE reset_token
                SET created_at = now() - interval '2 hours',
                    expires_at = now() - interval '90 minutes'
                WHERE user_id = :user_id
                """
            ),
            {"user_id": str(user.user_id)},
        )

    deleted_count = cleanup_reset_tokens(hours=1, batch=500)

    assert deleted_count == 1

    with db_engine.begin() as conn:
        remaining = conn.execute(text("SELECT count(*) FROM reset_token")).scalar_one()

    assert remaining == 0