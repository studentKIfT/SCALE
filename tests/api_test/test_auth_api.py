"""
API-level tests for /auth/ endpoints.

Verifies HTTP status codes, input validation, and response shapes.
The DB layer is fully mocked — no real database required.
"""
import uuid
import pytest

ADMIN_ID = "00000000-0000-0000-0000-000000000001"


# =============================================================================
# POST /auth/register
# =============================================================================

class TestRegister:
    URL = "/auth/register"

    def test_success(self, client, user_db, make_user):
        user_db.get_query.return_value = None
        user_db.create_user.return_value = make_user()
        user_db.create_verification_token.return_value = "123456"

        resp = client.post(self.URL, json={
            "email": "new@example.com",
            "username": "newuser",
            "password": "ValidPass1!",
        })
        assert resp.status_code == 201
        assert "Registration successful" in resp.json["message"]

    def test_missing_body_returns_400(self, client):
        # Send correct Content-Type with no body so Flask-RESTX doesn't 415
        resp = client.post(self.URL, content_type="application/json")
        assert resp.status_code == 400

    def test_invalid_email_format_returns_400(self, client, user_db):
        user_db.get_query.return_value = None
        resp = client.post(self.URL, json={
            "email": "not-an-email",
            "username": "user",
            "password": "ValidPass1!",
        })
        assert resp.status_code == 400

    def test_weak_password_too_short_returns_400(self, client, user_db):
        user_db.get_query.return_value = None
        resp = client.post(self.URL, json={
            "email": "a@b.com",
            "username": "user",
            "password": "Ab1!",
        })
        assert resp.status_code == 400

    def test_weak_password_no_special_char_returns_400(self, client, user_db):
        user_db.get_query.return_value = None
        resp = client.post(self.URL, json={
            "email": "a@b.com",
            "username": "user",
            "password": "NoSpecial1A",
        })
        assert resp.status_code == 400

    def test_weak_password_no_uppercase_returns_400(self, client, user_db):
        user_db.get_query.return_value = None
        resp = client.post(self.URL, json={
            "email": "a@b.com",
            "username": "user",
            "password": "nouppercase1!",
        })
        assert resp.status_code == 400

    def test_duplicate_email_returns_409(self, client, user_db, make_user):
        user_db.get_query.return_value = make_user(email="taken@example.com")
        resp = client.post(self.URL, json={
            "email": "taken@example.com",
            "username": "newuser",
            "password": "ValidPass1!",
        })
        assert resp.status_code == 409


# =============================================================================
# POST /auth/login
# =============================================================================

class TestLogin:
    URL = "/auth/login"

    def _hashed(self, app, plain):
        from src.orchestrator.api import bcrypt
        with app.app_context():
            return bcrypt.generate_password_hash(plain).decode("utf-8")

    def test_login_with_email_success(self, app, client, user_db, make_user):
        pw_hash = self._hashed(app, "ValidPass1!")
        user = make_user(user_id=uuid.UUID(ADMIN_ID), password_hash=pw_hash)
        user_db.get_query.side_effect = lambda **kw: user if "email" in kw else None

        resp = client.post(self.URL, json={"login": "test@example.com", "password": "ValidPass1!"})
        assert resp.status_code == 200
        assert resp.json["user"]["email"] == user.email

    def test_login_with_username_success(self, app, client, user_db, make_user):
        pw_hash = self._hashed(app, "ValidPass1!")
        user = make_user(user_id=uuid.UUID(ADMIN_ID), password_hash=pw_hash)
        # email lookup → None, username lookup → user
        user_db.get_query.side_effect = lambda **kw: None if "email" in kw else user

        resp = client.post(self.URL, json={"login": "testuser", "password": "ValidPass1!"})
        assert resp.status_code == 200

    def test_user_not_found_returns_401(self, client, user_db):
        # Explicitly clear: both email and username lookups return None
        user_db.get_query.return_value = None
        resp = client.post(self.URL, json={"login": "ghost@example.com", "password": "ValidPass1!"})
        assert resp.status_code == 401

    def test_wrong_password_returns_401(self, app, client, user_db, make_user):
        pw_hash = self._hashed(app, "RealPass1!")
        user = make_user(password_hash=pw_hash)
        user_db.get_query.return_value = user
        resp = client.post(self.URL, json={"login": "test@example.com", "password": "WrongPass1!"})
        assert resp.status_code == 401

    def test_unactivated_account_returns_403(self, app, client, user_db, make_user):
        pw_hash = self._hashed(app, "ValidPass1!")
        user = make_user(is_activated=False, password_hash=pw_hash)
        user_db.get_query.return_value = user
        resp = client.post(self.URL, json={"login": "inactive@example.com", "password": "ValidPass1!"})
        assert resp.status_code == 403

    def test_missing_password_returns_400(self, client):
        resp = client.post(self.URL, json={"login": "a@b.com"})
        assert resp.status_code == 400

    def test_missing_login_returns_400(self, client):
        resp = client.post(self.URL, json={"password": "ValidPass1!"})
        assert resp.status_code == 400

    def test_login_response_contains_user_fields(self, app, client, user_db, make_user):
        pw_hash = self._hashed(app, "ValidPass1!")
        user = make_user(user_id=uuid.UUID(ADMIN_ID), password_hash=pw_hash)
        user_db.get_query.return_value = user

        resp = client.post(self.URL, json={"login": "test@example.com", "password": "ValidPass1!"})
        assert resp.status_code == 200
        for field in ("id", "username", "email", "role"):
            assert field in resp.json["user"]


# =============================================================================
# POST /auth/logout
# =============================================================================

class TestLogout:
    URL = "/auth/logout"

    def test_authenticated_user_can_logout(self, client, user_token, user_db, make_user):
        # user_db already has a truthy default after reset — user lookup passes
        resp = client.post(
            self.URL,
            headers={"Authorization": f"Bearer {user_token}"},
        )
        assert resp.status_code == 200

    def test_unauthenticated_returns_401(self, client):
        resp = client.post(self.URL)
        assert resp.status_code == 401


# =============================================================================
# POST /auth/reset-password
# =============================================================================

class TestResetPassword:
    URL = "/auth/reset-password"

    def test_known_user_triggers_reset_email(self, client, user_db, make_user):
        user_db.get_query.return_value = make_user()
        user_db.create_reset_token.return_value = "654321"
        resp = client.post(self.URL, json={"login": "test@example.com"})
        assert resp.status_code == 201

    def test_unknown_login_returns_400(self, client, user_db):
        user_db.get_query.return_value = None
        resp = client.post(self.URL, json={"login": "nobody@example.com"})
        assert resp.status_code == 400

    def test_missing_body_returns_401(self, client):
        # Empty dict is falsy → route's `if not data` check fires → abort(401)
        resp = client.post(self.URL, json={})
        assert resp.status_code == 401


# =============================================================================
# POST /auth/resend-verification
# =============================================================================

class TestResendVerification:
    URL = "/auth/resend-verification"

    def test_always_returns_200_to_prevent_enumeration(self, client, user_db):
        user_db.get_query.return_value = None
        resp = client.post(self.URL, json={"email": "anyone@example.com"})
        assert resp.status_code == 200

    def test_missing_email_returns_400(self, client):
        resp = client.post(self.URL, json={})
        assert resp.status_code == 400
