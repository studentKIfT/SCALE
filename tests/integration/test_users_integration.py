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


def _create_and_login_user(client, user_repo, email: str, username: str, password: str = "StrongPass1!"):
    _register(client, email, username, password)
    _verify(client, user_repo, email)
    login_response = client.post(
        "/auth/login",
        json={
            "login": email,
            "password": password,
        },
    )
    assert login_response.status_code == 200
    return login_response


def test_get_me_returns_current_user_profile_and_preferences(client, user_repo):
    _create_and_login_user(client, user_repo, "me@example.com", "me_user")

    response = client.get("/users/me")

    assert response.status_code == 200
    body = response.get_json()

    assert body["account"]["email"] == "me@example.com"
    assert body["account"]["username"] == "me_user"
    assert body["account"]["role"] == "user"

    assert body["preferences"]["theme"] == "auto"
    assert body["preferences"]["llm_model"] == "default"
    assert isinstance(body["preferences"]["settings_json"], dict)


def test_update_me_changes_email_username_and_password(client, user_repo):
    _create_and_login_user(client, user_repo, "old@example.com", "old_user", "StrongPass1!")

    response = client.put(
        "/users/me/update",
        json={
            "email": "new@example.com",
            "username": "new_user",
            "password": "NewStrongPass1!",
        },
    )

    assert response.status_code == 200
    body = response.get_json()

    assert body["user"]["email"] == "new@example.com"
    assert body["user"]["username"] == "new_user"

    updated_user = user_repo.get_query(email="new@example.com")
    assert updated_user is not None
    assert updated_user.username == "new_user"

    fresh_client = client.application.test_client()
    login_response = fresh_client.post(
        "/auth/login",
        json={
            "login": "new@example.com",
            "password": "NewStrongPass1!",
        },
    )
    assert login_response.status_code == 200


def test_update_me_rejects_duplicate_email(client, user_repo):
    _create_and_login_user(client, user_repo, "first@example.com", "first_user")

    second_client = client.application.test_client()
    _create_and_login_user(second_client, user_repo, "second@example.com", "second_user")

    response = second_client.put(
        "/users/me/update",
        json={"email": "first@example.com"},
    )

    assert response.status_code == 409
    assert "Email already in use" in response.get_json()["message"]


def test_admin_can_promote_and_strip_user(client, user_repo, db_engine):
    admin_client = client.application.test_client()
    target_client = client.application.test_client()

    _create_and_login_user(admin_client, user_repo, "admin@example.com", "admin_user")
    admin_user = user_repo.get_query(email="admin@example.com")
    user_repo.set_admin(admin_user.user_id)

    # дуже важливо: перелогінюємося, щоб JWT отримав role='admin'
    relogin_response = admin_client.post(
        "/auth/login",
        json={
            "login": "admin@example.com",
            "password": "StrongPass1!",
        },
    )
    assert relogin_response.status_code == 200

    _create_and_login_user(target_client, user_repo, "target@example.com", "target_user")

    promote_response = admin_client.post(
        "/users/admin/promote",
        json={"email": "target@example.com"},
    )
    assert promote_response.status_code == 200

    with db_engine.begin() as conn:
        promoted_role = conn.execute(
            text("SELECT role FROM user_account WHERE email = :email"),
            {"email": "target@example.com"},
        ).scalar_one()

    assert promoted_role == "admin"

    strip_response = admin_client.post(
        "/users/admin/strip",
        json={"email": "target@example.com"},
    )
    assert strip_response.status_code == 200

    with db_engine.begin() as conn:
        stripped_role = conn.execute(
            text("SELECT role FROM user_account WHERE email = :email"),
            {"email": "target@example.com"},
        ).scalar_one()

    assert stripped_role == "user"


def test_non_admin_cannot_promote_user(client, user_repo):
    _create_and_login_user(client, user_repo, "plain@example.com", "plain_user")

    response = client.post(
        "/users/admin/promote",
        json={"email": "nobody@example.com"},
    )

    assert response.status_code == 403
    assert "Admin access required" in response.get_json()["message"]