from __future__ import annotations

from sqlalchemy import text


class FakeReport:
    def as_interaction_response(self):
        return {
            "interaction_id": "11111111-1111-1111-1111-111111111111",
            "message": {
                "message_id": "22222222-2222-2222-2222-222222222222",
                "text": "draw a resistor divider",
            },
            "llm_response": "generated with fake flow",
            "spice_output": {
                "spice_id": "33333333-3333-3333-3333-333333333333",
                "spice_text": "* fake\nR1 in out 1k\nR2 out 0 2k\n.end",
                "status": "VALID",
                "created_at": "2026-01-01T00:00:00+00:00",
            },
            "artifacts": [],
            "created_at": "2026-01-01T00:00:00+00:00",
        }


def test_create_guest_chat_sets_guest_cookie_and_persists_session(client, db_engine):
    response = client.post(
        "/sessions/",
        json={"title": "My first guest chat"},
    )

    assert response.status_code == 201
    body = response.get_json()
    assert body["title"] == "My first guest chat"
    assert body["message_count"] == 0
    assert body["is_anonymous"] is True

    cookies = "\n".join(response.headers.getlist("Set-Cookie"))
    assert "guest_access_token=" in cookies

    with db_engine.begin() as conn:
        row = conn.execute(
            text(
                """
                SELECT title, user_id, guest_session_id
                FROM chat_session
                WHERE session_id = :session_id
                """
            ),
            {"session_id": body["session_id"]},
        ).mappings().one()

    assert row["title"] == "My first guest chat"
    assert row["user_id"] is None
    assert row["guest_session_id"] is not None


def test_list_guest_chats_returns_only_current_guest_sessions(client):
    client.post("/sessions/", json={"title": "Chat A"})
    client.post("/sessions/", json={"title": "Chat B"})

    response = client.get("/sessions/")

    assert response.status_code == 200
    body = response.get_json()
    assert body["total"] == 2
    titles = {chat["title"] for chat in body["chats"]}
    assert titles == {"Chat A", "Chat B"}
    assert all(chat["is_anonymous"] is True for chat in body["chats"])


def test_get_chat_history_for_new_chat_is_empty(client):
    create_response = client.post("/sessions/", json={"title": "Empty history"})
    session_id = create_response.get_json()["session_id"]

    response = client.get(f"/sessions/{session_id}")

    assert response.status_code == 200
    body = response.get_json()
    assert body["session_id"] == session_id
    assert body["history"] == []
    assert body["has_more"] is False


def test_send_message_uses_main_flow_and_stores_user_message(monkeypatch, client, db_engine):
    import src.orchestrator.api.chats as chats_module

    monkeypatch.setattr(chats_module.main_flow_control, "attempt_generation", lambda *args, **kwargs: FakeReport())

    create_response = client.post("/sessions/", json={"title": "Flow test"})
    session_id = create_response.get_json()["session_id"]

    response = client.post(
        f"/sessions/{session_id}",
        json={"text": "draw a resistor divider"},
    )

    assert response.status_code == 201
    body = response.get_json()
    assert body["interaction_id"] == "11111111-1111-1111-1111-111111111111"
    assert body["spice_output"]["status"] == "VALID"
    assert "fake" in body["spice_output"]["spice_text"]

    with db_engine.begin() as conn:
        message_row = conn.execute(
            text(
                """
                SELECT role, user_text
                FROM chat_message
                WHERE session_id = :session_id
                ORDER BY created_at DESC
                LIMIT 1
                """
            ),
            {"session_id": session_id},
        ).mappings().one()

    assert message_row["role"] == "user"
    assert message_row["user_text"] == "draw a resistor divider"