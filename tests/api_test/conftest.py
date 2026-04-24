"""
Shared fixtures for Flask API tests.

Sets up a fully mocked Flask test application — no real database,
no real LLM services. All DB calls are intercepted via MagicMock.
"""
import os
import sys
import types
import uuid
from pathlib import Path
from unittest.mock import MagicMock
import pytest

# ---------------------------------------------------------------------------
# 1. Environment — required before any app import
# ---------------------------------------------------------------------------
_TEST_ENV = {
    "POSTGRES_DB":            "test_db",
    "POSTGRES_USER":          "test_user",
    "POSTGRES_PASSWORD":      "test_pass",
    "POSTGRES_HOST":          "localhost",
    "POSTGRES_PORT":          "5432",
    # Keys must be >= 32 bytes to satisfy HMAC minimum length
    "JWT_SECRET_KEY":         "test-jwt-secret-key-at-least-32-bytes-long!!",
    "FLASK_SECRET_KEY":       "test-flask-secret-key-at-least-32-bytes-long!",
    "DEFAULT_ADMIN_USERNAME": "",
    "DEFAULT_ADMIN_EMAIL":    "",
    "DEFAULT_ADMIN_PASSWORD": "",
}
for _k, _v in _TEST_ENV.items():
    os.environ.setdefault(_k, _v)

# ---------------------------------------------------------------------------
# 2. Stub heavy / external modules before Flask app is imported
# ---------------------------------------------------------------------------
_mock_user_db = MagicMock()
_mock_chat_db = MagicMock()
_mock_kb_db   = MagicMock()

# get_query returns None at module load → seed logic in __init__.py is skipped
_mock_user_db.get_query.return_value = None

_db_module = MagicMock()
_db_module.user_db_interactor       = _mock_user_db
_db_module.chat_db_interactor       = _mock_chat_db
_db_module.knowledge_db_interactor  = _mock_kb_db

for _name, _stub in {
    # DB package and every submodule/sub-package inside it
    "src.orchestrator.db":                        _db_module,
    "src.orchestrator.db.session":                MagicMock(),
    "src.orchestrator.db.engine":                 MagicMock(),
    "src.orchestrator.db.ping":                   MagicMock(),
    "src.orchestrator.db.user_interactor":        MagicMock(),
    "src.orchestrator.db.chats_interactor":       MagicMock(),
    "src.orchestrator.db.kb_interactor":          MagicMock(),
    "src.orchestrator.db.models":                 MagicMock(),
    "src.orchestrator.db.models.base":            MagicMock(),
    "src.orchestrator.db.models.models":          MagicMock(),
    # Service layer
    "src.orchestrator.service":                   MagicMock(),
    "src.orchestrator.service.email_service":     MagicMock(mail=MagicMock()),
    "src.orchestrator.service.errors":            MagicMock(),
    "src.orchestrator.service.kb_service":        MagicMock(),
    "src.orchestrator.service.user_service":      MagicMock(),
    "src.orchestrator.service.chat_service":      MagicMock(),
    "src.orchestrator.service.artifact_service":  MagicMock(),
    # Maintenance (proper package stub so submodule imports don't raise
    # "is not a package" when integration tests run in the same session)
    "src.orchestrator.maintenance":               types.SimpleNamespace(
        __path__=[str(Path(__file__).resolve().parents[2] / "src" / "orchestrator" / "maintenance")],
        __package__="src.orchestrator.maintenance",
    ),
    # Top-level service / AI
    "src.service_manager":                        MagicMock(),
    "src.service_manager.main_flow_control":      MagicMock(),
}.items():
    sys.modules.setdefault(_name, _stub)

# Stub src.llm_services as a proper package so llm_test/rag_test can still
# import real submodules (generation_llm, knowledge_rag, …) when all tests
# run together. A plain MagicMock has no __path__ and blocks submodule imports.
if "src.llm_services" not in sys.modules:
    _llm_pkg = types.ModuleType("src.llm_services")
    _llm_pkg.__path__ = [
        str(Path(__file__).resolve().parents[2] / "src" / "llm_services")
    ]
    _llm_pkg.__package__ = "src.llm_services"
    _llm_pkg.ai_controller = MagicMock()
    sys.modules["src.llm_services"] = _llm_pkg
    sys.modules.setdefault("src.llm_services.ai_controller", MagicMock())

# ---------------------------------------------------------------------------
# 3. Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture(scope="session")
def app():
    """Create the Flask test app (imported once per session)."""
    from src.orchestrator.api import app as flask_app
    flask_app.config.update(
        TESTING=True,
        JWT_COOKIE_SECURE=False,
        # Accept tokens from both cookies AND Authorization header so tests
        # can use  headers={"Authorization": "Bearer <token>"}  reliably.
        JWT_TOKEN_LOCATION=["cookies", "headers"],
        JWT_SECRET_KEY=_TEST_ENV["JWT_SECRET_KEY"],
    )
    yield flask_app


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def user_db():
    """
    Mocked user_db_interactor — fully reset between tests.

    reset_mock(return_value=True, side_effect=True) clears call counts,
    return_value, AND side_effect on the mock and all its children.
    Without clearing side_effect, a side_effect set in one test leaks
    into the next test and overrides any return_value set there.

    After the reset, get_query.return_value is a fresh MagicMock (truthy),
    so the JWT user_lookup_callback in __init__.py finds a 'valid' user and
    @jwt_required() passes by default.  Tests that need get_query to return
    None (or a specific object) set it explicitly in the test body.
    """
    _mock_user_db.reset_mock(return_value=True, side_effect=True)
    return _mock_user_db


def _make_user(
    user_id=None,
    username="testuser",
    email="test@example.com",
    role="user",
    is_activated=True,
    password_hash=None,
):
    u = MagicMock()
    u.user_id       = user_id or uuid.uuid4()
    u.username      = username
    u.email         = email
    u.role          = role
    u.is_activated  = is_activated
    u.password_hash = password_hash or "$2b$12$placeholder"
    u.created_at    = None
    return u


@pytest.fixture()
def make_user():
    return _make_user


@pytest.fixture()
def admin_token(app):
    from flask_jwt_extended import create_access_token
    with app.app_context():
        return create_access_token(
            identity="00000000-0000-0000-0000-000000000001",
            additional_claims={"role": "admin"},
        )


@pytest.fixture()
def user_token(app):
    from flask_jwt_extended import create_access_token
    with app.app_context():
        return create_access_token(
            identity="00000000-0000-0000-0000-000000000002",
            additional_claims={"role": "user"},
        )
