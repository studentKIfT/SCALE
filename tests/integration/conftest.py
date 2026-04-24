from __future__ import annotations

import os
import sys
import types
from pathlib import Path

import pytest
from sqlalchemy import create_engine, text
from testcontainers.postgres import PostgresContainer

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))


# ---------------------------------------------------------------------------
# Runtime stubs
# ---------------------------------------------------------------------------
# Importing src.orchestrator.api pulls src.service_manager and src.llm_services
# at import time. Those modules bring in LLM / RAG runtime that we do not want
# in integration tests. We only need the Flask API + real PostgreSQL.


def _install_runtime_stubs() -> None:
    if "src.service_manager" not in sys.modules:
        service_manager = types.ModuleType("src.service_manager")

        class _DummyReport:
            def as_interaction_response(self):
                return {
                    "interaction_id": "00000000-0000-0000-0000-000000000000",
                    "message": None,
                    "llm_response": "stubbed main flow",
                    "spice_output": {
                        "spice_id": "00000000-0000-0000-0000-000000000001",
                        "spice_text": "* stub\n.end",
                        "status": "VALID",
                        "created_at": "2026-01-01T00:00:00+00:00",
                    },
                    "artifacts": [],
                    "created_at": "2026-01-01T00:00:00+00:00",
                }

        class _DummyMainFlowControl:
            def attempt_generation(self, *args, **kwargs):
                return _DummyReport()

            def ingest_document_from_knowledgebase(self, *args, **kwargs):
                return "00000000-0000-0000-0000-000000000010"

        service_manager.main_flow_control = _DummyMainFlowControl()
        sys.modules["src.service_manager"] = service_manager

    if "src.llm_services" not in sys.modules:
        llm_services = types.ModuleType("src.llm_services")

        class _DummyAIController:
            def reindex(self):
                return None

            def remove_document(self, *args, **kwargs):
                return None

        llm_services.ai_controller = _DummyAIController()
        sys.modules["src.llm_services"] = llm_services


_install_runtime_stubs()


# ---------------------------------------------------------------------------
# DB helpers
# ---------------------------------------------------------------------------


def apply_sql_migrations(engine) -> None:
    migration_dir = REPO_ROOT / "db" / "migrations"
    migration_files = sorted(migration_dir.glob("V*.sql"))
    if not migration_files:
        raise RuntimeError(f"No migration files found in {migration_dir}")

    with engine.begin() as conn:
        for migration_file in migration_files:
            sql = migration_file.read_text(encoding="utf-8")
            conn.exec_driver_sql(sql)


def truncate_all_tables(engine) -> None:
    with engine.begin() as conn:
        tables = conn.execute(
            text(
                """
                SELECT tablename
                FROM pg_tables
                WHERE schemaname = 'public'
                ORDER BY tablename
                """
            )
        ).scalars().all()

        if not tables:
            return

        joined = ", ".join(f'"{table}"' for table in tables)
        conn.execute(text(f"TRUNCATE TABLE {joined} RESTART IDENTITY CASCADE"))


# ---------------------------------------------------------------------------
# Pytest fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(scope="session")
def db_url() -> str:
    external_url = os.environ.get("TEST_DATABASE_URL")
    if external_url:
        # CI: use the PostgreSQL service defined directly in the CI job —
        # no Docker required, no testcontainers.
        os.environ["DATABASE_URL"] = external_url
        yield external_url
    else:
        # Local dev: spin up a real PostgreSQL container via testcontainers.
        with PostgresContainer(
            "postgres:16",
            username="postgres",
            password="postgres",
            dbname="scale_test_db",
        ) as container:
            url = container.get_connection_url()
            os.environ["DATABASE_URL"] = url
            yield url


@pytest.fixture(scope="session")
def db_engine(db_url):
    engine = create_engine(db_url, future=True)
    apply_sql_migrations(engine)
    yield engine
    engine.dispose()


@pytest.fixture(scope="session")
def app(db_url, db_engine, tmp_path_factory):
    artifacts_dir = tmp_path_factory.mktemp("artifacts")
    kb_dir = tmp_path_factory.mktemp("knowledgebase")

    os.environ.update(
        {
            "DATABASE_URL": db_url,
            "POSTGRES_DB": "scale_test_db",
            "POSTGRES_USER": "postgres",
            "POSTGRES_PASSWORD": "postgres",
            "POSTGRES_HOST": "localhost",
            "POSTGRES_PORT": "5432",
            "FLASK_ENV": "testing",
            "FLASK_SECRET_KEY": "test-flask-secret-key-at-least-32-bytes-long!!",
            "JWT_SECRET_KEY": "test-jwt-secret-key-at-least-32-bytes-long!!",
            "DEFAULT_ADMIN_USERNAME": "test-admin",
            "DEFAULT_ADMIN_EMAIL": "",
            "DEFAULT_ADMIN_PASSWORD": "",
            "MAIL_USERNAME": "",
            "MAIL_PASSWORD": "",
            "FRONTEND_URL": "http://localhost",
            "RESET_PASSWORD_PATH": "/auth/verify-reset-token",
            "VERIFY_EMAIL_PATH": "/auth/verify-email",
            "CHUNK_SIZE": "1000",
            "OVERLAP": "150",
            "ARTIFACTS_DIR": str(artifacts_dir),
            "KB_DIR": str(kb_dir),
        }
    )

    # When running alongside api_test, that conftest installs DB/service/maintenance
    # stubs in sys.modules at collection time (before any fixtures run).
    # We must evict those stubs so the Flask app is re-imported with real modules
    # that connect to the testcontainer database.
    _prefixes = (
        "src.orchestrator.db",
        "src.orchestrator.service",
        "src.orchestrator.maintenance",
        "src.orchestrator.api",
    )
    for _mod in list(sys.modules.keys()):
        if any(_mod == p or _mod.startswith(p + ".") for p in _prefixes):
            del sys.modules[_mod]

    from src.orchestrator.api import app as flask_app
    import src.orchestrator.api.auth as auth_module

    flask_app.config["TESTING"] = True

    auth_module.send_verification_email = lambda *args, **kwargs: None
    auth_module.send_reset_password_email = lambda *args, **kwargs: None

    yield flask_app


@pytest.fixture()
def client(app, db_engine):
    truncate_all_tables(db_engine)
    with app.test_client() as test_client:
        yield test_client


@pytest.fixture()
def db_session_factory():
    from src.orchestrator.db.session import SessionLocal

    return SessionLocal


@pytest.fixture()
def user_repo():
    from src.orchestrator.db import user_db_interactor

    return user_db_interactor


@pytest.fixture()
def chat_repo():
    from src.orchestrator.db import chat_db_interactor

    return chat_db_interactor
