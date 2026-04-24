from __future__ import annotations

from sqlalchemy import text


def _register(client, email: str, username: str, password: str = "StrongPass1!"):
    return client.post(
        "/auth/register",
        json={
            "email": email,
            "username": username,
            "password": password,
        },
    )


def _verify(client, user_repo, email: str):
    user = user_repo.get_query(email=email)
    code = user_repo.create_verification_token(user.user_id)
    return client.post(
        "/auth/verify-email",
        json={
            "email": email,
            "code": code,
        },
    )


def test_register_creates_inactive_user_and_default_preferences(client, db_engine):
    response = _register(client, "user1@example.com", "user1")

    assert response.status_code == 201
    body = response.get_json()
    assert "Registration successful" in body["message"]

    with db_engine.begin() as conn:
        user_row = conn.execute(
            text(
                """
                SELECT user_id, email, username, is_activated
                FROM user_account
                WHERE email = :email
                """
            ),
            {"email": "user1@example.com"},
        ).mappings().one()

        pref_row = conn.execute(
            text(
                """
                SELECT up.user_id
                FROM user_preference up
                JOIN user_account ua ON ua.user_id = up.user_id
                WHERE ua.email = :email
                """
            ),
            {"email": "user1@example.com"},
        ).fetchone()

    assert user_row["username"] == "user1"
    assert user_row["is_activated"] is False
    assert pref_row is not None


def test_verify_email_activates_user_and_sets_jwt_cookies(client, user_repo):
    _register(client, "user2@example.com", "user2")

    response = _verify(client, user_repo, "user2@example.com")

    assert response.status_code == 200
    body = response.get_json()
    assert body["user"]["email"] == "user2@example.com"
    assert body["user"]["username"] == "user2"

    updated_user = user_repo.get_query(email="user2@example.com")
    assert updated_user is not None
    assert updated_user.is_activated is True
    assert updated_user.last_login_at is not None

    cookies = "\n".join(response.headers.getlist("Set-Cookie"))
    assert "access_token=" in cookies
    assert "refresh_token=" in cookies


def test_login_rejects_unactivated_user(client):
    _register(client, "user3@example.com", "user3")

    response = client.post(
        "/auth/login",
        json={
            "login": "user3@example.com",
            "password": "StrongPass1!",
        },
    )

    assert response.status_code == 403
    assert "Account not activated" in response.get_json()["message"]


def test_login_accepts_activated_user_and_sets_jwt_cookies(client, user_repo):
    _register(client, "user4@example.com", "user4")
    _verify(client, user_repo, "user4@example.com")

    response = client.post(
        "/auth/login",
        json={
            "login": "user4@example.com",
            "password": "StrongPass1!",
        },
    )

    assert response.status_code == 200
    body = response.get_json()
    assert body["user"]["email"] == "user4@example.com"

    cookies = "\n".join(response.headers.getlist("Set-Cookie"))
    assert "access_token=" in cookies
    assert "refresh_token=" in cookies


def test_verify_email_claims_existing_guest_chats_and_clears_guest_cookie(client, user_repo, db_engine):
    guest_chat_response = client.post(
        "/sessions/",
        json={"title": "Guest chat before signup"},
    )
    assert guest_chat_response.status_code == 201
    guest_chat_id = guest_chat_response.get_json()["session_id"]

    _register(client, "claimed@example.com", "claimed_user")
    verify_response = _verify(client, user_repo, "claimed@example.com")

    assert verify_response.status_code == 200

    verified_user = user_repo.get_query(email="claimed@example.com")
    with db_engine.begin() as conn:
        row = conn.execute(
            text(
                """
                SELECT user_id, guest_session_id
                FROM chat_session
                WHERE session_id = :session_id
                """
            ),
            {"session_id": guest_chat_id},
        ).mappings().one()

    assert str(row["user_id"]) == str(verified_user.user_id)
    assert row["guest_session_id"] is None

    cookies = "\n".join(verify_response.headers.getlist("Set-Cookie"))
    assert "guest_access_token=" in cookies