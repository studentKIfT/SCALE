"""
API-level tests for /users/ endpoints.

Verifies authentication guards, profile operations, and admin actions.
The DB layer is fully mocked — no real database required.

All authenticated requests use  Authorization: Bearer <token>  because
Flask-JWT-Extended reads it reliably from the test client, whereas the
raw Cookie header can be unreliable in Werkzeug's test environment.
"""
import uuid
import pytest

ADMIN_ID = "00000000-0000-0000-0000-000000000001"
USER_ID  = "00000000-0000-0000-0000-000000000002"
OTHER_ID = "00000000-0000-0000-0000-000000000003"

def _bearer(token):
    return {"Authorization": f"Bearer {token}"}


# =============================================================================
# GET /users/me
# =============================================================================

class TestGetCurrentUser:
    URL = "/users/me"

    def test_returns_profile(self, client, user_token, user_db, make_user):
        user = make_user(user_id=uuid.UUID(USER_ID))
        user_db.get_query.return_value = user
        user_db.get_preferences.return_value = None

        resp = client.get(self.URL, headers=_bearer(user_token))
        assert resp.status_code == 200
        assert "account" in resp.json
        assert resp.json["account"]["email"] == user.email

    def test_response_contains_required_fields(self, client, user_token, user_db, make_user):
        user_db.get_query.return_value = make_user(user_id=uuid.UUID(USER_ID))
        user_db.get_preferences.return_value = None

        resp = client.get(self.URL, headers=_bearer(user_token))
        assert resp.status_code == 200
        for field in ("id", "username", "email", "role"):
            assert field in resp.json["account"]

    def test_unauthenticated_returns_401(self, client):
        resp = client.get(self.URL)
        assert resp.status_code == 401

    def test_deleted_user_returns_404(self, client, user_token, user_db, make_user):
        # First call: user_lookup_callback (JWT layer) → dummy user so JWT passes
        # Second call: route handler GET /users/me → None (simulates deleted user)
        dummy = make_user(user_id=uuid.UUID(USER_ID))
        user_db.get_query.side_effect = [dummy, None]

        resp = client.get(self.URL, headers=_bearer(user_token))
        assert resp.status_code == 404


# =============================================================================
# PUT /users/me/update
# =============================================================================

class TestUpdateCurrentUser:
    URL = "/users/me/update"

    def test_update_username_success(self, client, user_token, user_db, make_user):
        original = make_user(user_id=uuid.UUID(USER_ID), username="old")
        updated  = make_user(user_id=uuid.UUID(USER_ID), username="new")
        # calls: user_lookup (JWT) → original; find by JWT in route → original;
        #        check username conflict → None; reload after update → updated
        user_db.get_query.side_effect = [original, original, None, updated]

        resp = client.put(self.URL, json={"username": "new"}, headers=_bearer(user_token))
        assert resp.status_code == 200
        assert resp.json["user"]["username"] == "new"

    def test_username_conflict_returns_409(self, client, user_token, user_db, make_user):
        user  = make_user(user_id=uuid.UUID(USER_ID), username="mine")
        other = make_user(username="taken")
        # user_lookup → user; route find → user; conflict check → other
        user_db.get_query.side_effect = [user, user, other]

        resp = client.put(self.URL, json={"username": "taken"}, headers=_bearer(user_token))
        assert resp.status_code == 409

    def test_weak_password_returns_400(self, client, user_token, user_db, make_user):
        user = make_user(user_id=uuid.UUID(USER_ID))
        # user_lookup → user; route find → user
        user_db.get_query.side_effect = [user, user]
        resp = client.put(self.URL, json={"password": "weak"}, headers=_bearer(user_token))
        assert resp.status_code == 400

    def test_no_data_returns_400(self, client, user_token, user_db, make_user):
        user = make_user(user_id=uuid.UUID(USER_ID))
        user_db.get_query.side_effect = [user, user]
        resp = client.put(self.URL, content_type="application/json", headers=_bearer(user_token))
        assert resp.status_code == 400

    def test_unauthenticated_returns_401(self, client):
        resp = client.put(self.URL, json={"username": "x"})
        assert resp.status_code == 401

    def test_same_username_is_not_a_conflict(self, client, user_token, user_db, make_user):
        user = make_user(user_id=uuid.UUID(USER_ID), username="same")
        # username == user.username → no conflict check triggered → reload after (no-op update)
        user_db.get_query.side_effect = [user, user, user]

        resp = client.put(self.URL, json={"username": "same"}, headers=_bearer(user_token))
        assert resp.status_code == 200


# =============================================================================
# GET /users/admin/list
# =============================================================================

class TestAdminList:
    URL = "/users/admin/list"

    def test_admin_receives_list(self, client, admin_token, user_db, make_user):
        user_db.list_admins.return_value = [
            make_user(user_id=uuid.UUID(ADMIN_ID), username="admin", role="admin")
        ]
        resp = client.get(self.URL, headers=_bearer(admin_token))
        assert resp.status_code == 200
        assert len(resp.json["admins"]) == 1
        assert resp.json["admins"][0]["username"] == "admin"

    def test_regular_user_is_rejected_403(self, client, user_token, user_db, make_user):
        # user_db has truthy default after reset — user lookup passes
        resp = client.get(self.URL, headers=_bearer(user_token))
        assert resp.status_code == 403

    def test_unauthenticated_returns_401(self, client):
        resp = client.get(self.URL)
        assert resp.status_code == 401


# =============================================================================
# POST /users/admin/promote
# =============================================================================

class TestAdminPromote:
    URL = "/users/admin/promote"

    def test_promote_by_email(self, client, admin_token, user_db, make_user):
        target = make_user(username="target", role="user")
        # user_lookup gets default truthy mock; get_query for target returns target
        user_db.get_query.return_value = target

        resp = client.post(self.URL, json={"email": "target@example.com"},
                           headers=_bearer(admin_token))
        assert resp.status_code == 200
        user_db.set_admin.assert_called_once_with(target.user_id)

    def test_promote_by_username(self, client, admin_token, user_db, make_user):
        target = make_user(username="target", role="user")
        user_db.get_query.side_effect = lambda **kw: None if "email" in kw else target

        resp = client.post(self.URL, json={"username": "target"}, headers=_bearer(admin_token))
        assert resp.status_code == 200

    def test_unknown_user_returns_400(self, client, admin_token, user_db, make_user):
        # First call: JWT user-lookup → dummy (passes auth)
        # Second call: find target by email → None (not found → 400)
        dummy = make_user(user_id=uuid.UUID(ADMIN_ID))
        user_db.get_query.side_effect = [dummy, None]
        resp = client.post(self.URL, json={"email": "ghost@example.com"},
                           headers=_bearer(admin_token))
        assert resp.status_code == 400

    def test_missing_identifier_returns_400(self, client, admin_token, user_db):
        # user_db reset ensures clean truthy default for user-lookup
        resp = client.post(self.URL, json={}, headers=_bearer(admin_token))
        assert resp.status_code == 400

    def test_non_admin_is_rejected_403(self, client, user_token, user_db, make_user):
        resp = client.post(self.URL, json={"email": "x@x.com"}, headers=_bearer(user_token))
        assert resp.status_code == 403

    def test_unauthenticated_returns_401(self, client):
        resp = client.post(self.URL, json={"email": "x@x.com"})
        assert resp.status_code == 401


# =============================================================================
# POST /users/admin/strip
# =============================================================================

class TestAdminStrip:
    URL = "/users/admin/strip"

    def test_strip_other_admin(self, client, admin_token, user_db, make_user):
        target = make_user(user_id=uuid.UUID(OTHER_ID), username="other", role="admin")
        user_db.get_query.return_value = target

        resp = client.post(self.URL, json={"email": "other@example.com"},
                           headers=_bearer(admin_token))
        assert resp.status_code == 200
        user_db.strip_admin.assert_called_once_with(target.user_id)

    def test_cannot_strip_own_admin_rights_returns_403(self, client, admin_token, user_db, make_user):
        # target.user_id matches the JWT identity (ADMIN_ID)
        self_user = make_user(user_id=uuid.UUID(ADMIN_ID), role="admin")
        user_db.get_query.return_value = self_user

        resp = client.post(self.URL, json={"email": "self@example.com"},
                           headers=_bearer(admin_token))
        assert resp.status_code == 403
        user_db.strip_admin.assert_not_called()

    def test_unknown_user_returns_400(self, client, admin_token, user_db, make_user):
        # First call: JWT user-lookup → dummy (passes auth)
        # Second call: find target by email → None (not found → 400)
        dummy = make_user(user_id=uuid.UUID(ADMIN_ID))
        user_db.get_query.side_effect = [dummy, None]
        resp = client.post(self.URL, json={"email": "ghost@example.com"},
                           headers=_bearer(admin_token))
        assert resp.status_code == 400

    def test_non_admin_is_rejected_403(self, client, user_token, user_db, make_user):
        resp = client.post(self.URL, json={"email": "x@x.com"}, headers=_bearer(user_token))
        assert resp.status_code == 403

    def test_unauthenticated_returns_401(self, client):
        resp = client.post(self.URL, json={"email": "x@x.com"})
        assert resp.status_code == 401
