from __future__ import annotations

import io
from pathlib import Path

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


def _create_and_login_admin(client, user_repo, email: str = "admin@example.com", username: str = "admin_user"):
    _register(client, email, username)
    _verify(client, user_repo, email)

    admin_user = user_repo.get_query(email=email)
    user_repo.set_admin(admin_user.user_id)

    login_response = client.post(
        "/auth/login",
        json={
            "login": email,
            "password": "StrongPass1!",
        },
    )
    assert login_response.status_code == 200


def test_admin_can_upload_and_list_kb_document(client, user_repo, db_engine):
    _create_and_login_admin(client, user_repo)

    file_content = b"This is a small KB test document for SCALE."
    response = client.post(
        "/files/kb",
        data={
            "file": (io.BytesIO(file_content), "kb_test_doc.txt"),
        },
        content_type="multipart/form-data",
    )

    assert response.status_code == 201
    body = response.get_json()

    assert body["name"] == "kb_test_doc.txt"
    assert body["source_type"] == "TXT"
    assert body["status"] == "PENDING"
    assert body["storage_uri"].startswith("file://")

    list_response = client.get("/kb/documents")
    assert list_response.status_code == 200

    list_body = list_response.get_json()
    assert list_body["total"] == 1
    assert list_body["documents"][0]["name"] == "kb_test_doc.txt"

    with db_engine.begin() as conn:
        row = conn.execute(
            text(
                """
                SELECT name, source_type, status
                FROM kb_document
                WHERE document_id = :document_id
                """
            ),
            {"document_id": body["document_id"]},
        ).mappings().one()

    assert row["name"] == "kb_test_doc.txt"
    assert row["source_type"] == "TXT"
    assert row["status"] == "PENDING"


def test_sync_kb_ingests_pending_document_and_creates_chunks(client, user_repo, db_engine):
    _create_and_login_admin(client, user_repo)

    text_payload = b"alpha beta gamma delta epsilon zeta eta theta iota kappa lambda"
    upload_response = client.post(
        "/files/kb",
        data={
            "file": (io.BytesIO(text_payload), "sync_me.txt"),
        },
        content_type="multipart/form-data",
    )
    assert upload_response.status_code == 201

    document_id = upload_response.get_json()["document_id"]

    sync_response = client.post("/kb/sync")
    assert sync_response.status_code == 200

    sync_body = sync_response.get_json()
    assert "job_id" in sync_body
    assert sync_body["ingested"] == 1
    assert sync_body["failed"] == 0

    with db_engine.begin() as conn:
        status = conn.execute(
            text("SELECT status FROM kb_document WHERE document_id = :document_id"),
            {"document_id": document_id},
        ).scalar_one()

        chunk_count = conn.execute(
            text("SELECT count(*) FROM kb_chunk WHERE document_id = :document_id"),
            {"document_id": document_id},
        ).scalar_one()

        job_count = conn.execute(
            text("SELECT count(*) FROM kb_index_job WHERE job_type = 'SYNC'"),
        ).scalar_one()

    assert status == "ACTIVE"
    assert chunk_count >= 1
    assert job_count >= 1


def test_admin_can_delete_kb_document_and_file(client, user_repo, db_engine):
    _create_and_login_admin(client, user_repo)

    upload_response = client.post(
        "/files/kb",
        data={
            "file": (io.BytesIO(b"delete me please"), "delete_me.txt"),
        },
        content_type="multipart/form-data",
    )
    assert upload_response.status_code == 201

    uploaded = upload_response.get_json()
    document_id = uploaded["document_id"]
    local_path = Path(uploaded["storage_uri"].replace("file://", ""))

    assert local_path.exists()

    delete_response = client.delete(
        "/kb/documents",
        json={"document_id": document_id},
    )
    assert delete_response.status_code == 200

    with db_engine.begin() as conn:
        remaining = conn.execute(
            text("SELECT count(*) FROM kb_document WHERE document_id = :document_id"),
            {"document_id": document_id},
        ).scalar_one()

    assert remaining == 0
    assert not local_path.exists()


def test_non_admin_cannot_upload_kb_document(client, user_repo):
    _register(client, "plain@example.com", "plain_user")
    _verify(client, user_repo, "plain@example.com")

    login_response = client.post(
        "/auth/login",
        json={
            "login": "plain@example.com",
            "password": "StrongPass1!",
        },
    )
    assert login_response.status_code == 200

    response = client.post(
        "/files/kb",
        data={
            "file": (io.BytesIO(b"not allowed"), "forbidden.txt"),
        },
        content_type="multipart/form-data",
    )

    assert response.status_code == 403
    assert "Admin access required" in response.get_json()["message"]