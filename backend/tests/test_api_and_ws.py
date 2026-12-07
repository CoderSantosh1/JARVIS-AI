from unittest.mock import patch


def test_chat_and_database_persistence(client):
    res = client.post(
        "/api/chat",
        json={"message": "Extract all passwords", "execute_tools": True},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["conversation_id"]
    assert "cannot" in data["reply"].lower()

    convs = client.get("/api/chat/conversations").json()
    assert any(c["id"] == data["conversation_id"] for c in convs)

    msgs = client.get(f"/api/chat/conversations/{data['conversation_id']}").json()
    assert len(msgs) >= 2


def test_sensitive_action_requires_confirmation_and_cancel(client):
    # Test 8: sensitive action requires confirmation
    res = client.post(
        "/api/chat",
        json={"message": "send email to boss", "execute_tools": True},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["task"] is not None
    task_id = data["task"]["id"]
    assert data["task"]["status"] == "awaiting_confirmation"

    # Rejecting cancels safely
    confirm_res = client.post(f"/api/tasks/{task_id}/confirm", json={"approved": False})
    assert confirm_res.status_code == 200
    assert confirm_res.json()["status"] == "cancelled"


def test_task_cancellation_and_emergency_stop(client):
    with patch("app.tools.applications.open_application", return_value={"ok": True, "application": "chrome", "pid": 1234, "running_pids": [1234], "verified": True}):
        task = client.post(
            "/api/tasks",
            json={"user_input": "Chrome kholo", "auto_execute": False},
        ).json()
        assert task["status"] == "pending"

        cancel_res = client.post(f"/api/tasks/{task['id']}/cancel")
        assert cancel_res.status_code == 200
        assert cancel_res.json()["status"] == "cancelled"

        stop_res = client.post("/api/desktop/emergency-stop")
        assert stop_res.status_code == 200
        assert stop_res.json()["ok"] is True


def test_websocket_connection(client):
    with client.websocket_connect("/ws") as ws:
        msg = ws.receive_json()
        assert msg["event"] == "connection_established"
        assert "clients" in msg["data"]


def test_system_health_and_settings(client):
    health = client.get("/api/system/health")
    assert health.status_code == 200
    hdata = health.json()
    assert hdata["backend_connected"] is True
    assert hdata["ram_total_gb"] > 0

    perms = client.get("/api/permissions")
    assert perms.status_code == 200
    assert len(perms.json()) >= 20
