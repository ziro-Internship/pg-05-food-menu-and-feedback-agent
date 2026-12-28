
from fastapi.testclient import TestClient

import app.api as api_module
from app.llm import OfflineLLM
from app.graph import build_graph


# Use OfflineLLM for predictable API testing.
api_module.graph = build_graph(llm=OfflineLLM())

client = TestClient(api_module.app)


def create_pending_action(thread_id):
    response = client.post(
        "/chat",
        json={
            "thread_id": thread_id,
            "message": "send Asha: meeting at 5",
        },
    )

    assert response.status_code == 200
    assert response.json()["pending_action"]["name"] == "send_message"


# ---------------- BASIC API TESTS ----------------

def test_health():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"ok": True}


def test_chat_and_approve():
    create_pending_action("api1")

    response = client.post(
        "/approve",
        json={
            "thread_id": "api1",
            "approve": True,
        },
    )

    assert response.status_code == 200
    assert "(demo) message to Asha" in response.json()["reply"]
    assert response.json()["pending_action"] is None


def test_reject_action():
    create_pending_action("api2")

    response = client.post(
        "/approve",
        json={
            "thread_id": "api2",
            "approve": False,
        },
    )

    assert response.status_code == 200
    assert response.json()["pending_action"] is None
    assert response.json()["reply"] == "Okay, I won't do that."


def test_approval_without_pending_action():
    response = client.post(
        "/approve",
        json={
            "thread_id": "unknown-thread",
            "approve": True,
        },
    )

    assert response.status_code == 409


def test_approval_cannot_be_reused():
    create_pending_action("api3")

    first = client.post(
        "/approve",
        json={
            "thread_id": "api3",
            "approve": True,
        },
    )

    assert first.status_code == 200

    second = client.post(
        "/approve",
        json={
            "thread_id": "api3",
            "approve": True,
        },
    )

    assert second.status_code == 409


def test_modified_pending_action_is_rejected():
    create_pending_action("api4")

    config = {
        "configurable": {
            "thread_id": "api4"
        }
    }

    snapshot = api_module.graph.get_state(config)
    pending = snapshot.values["pending_action"]

    modified = dict(pending)
    modified["args"] = {
        **pending["args"],
        "message": "different unauthorized message",
    }

    api_module.graph.update_state(
        config,
        {"pending_action": modified},
    )

    response = client.post(
        "/approve",
        json={
            "thread_id": "api4",
            "approve": True,
        },
    )

    assert response.status_code == 409


# ---------------- DAY 13: EDGE CASE TESTS ----------------

def test_chat_rejects_empty_message():
    response = client.post(
        "/chat",
        json={
            "thread_id": "edge-empty-message",
            "message": "",
        },
    )

    assert response.status_code == 422


def test_chat_rejects_missing_thread_id():
    response = client.post(
        "/chat",
        json={
            "message": "Show today's menu",
        },
    )

    assert response.status_code == 422


def test_chat_rejects_empty_thread_id():
    response = client.post(
        "/chat",
        json={
            "thread_id": "",
            "message": "Show today's menu",
        },
    )

    assert response.status_code == 422


def test_chat_rejects_message_over_max_length():
    response = client.post(
        "/chat",
        json={
            "thread_id": "edge-long-message",
            "message": "A" * 4001,
        },
    )

    assert response.status_code == 422


def test_approve_rejects_missing_approve_field():
    response = client.post(
        "/approve",
        json={
            "thread_id": "edge-missing-approve",
        },
    )

    assert response.status_code == 422


def test_approve_rejects_empty_thread_id():
    response = client.post(
        "/approve",
        json={
            "thread_id": "",
            "approve": True,
        },
    )

    assert response.status_code == 422


def test_chat_handles_agent_execution_error(monkeypatch):
    def failing_invoke(*args, **kwargs):
        raise RuntimeError("Simulated agent failure")

    monkeypatch.setattr(
        api_module.graph,
        "invoke",
        failing_invoke,
    )

    response = client.post(
        "/chat",
        json={
            "thread_id": "edge-agent-error",
            "message": "Show today's menu",
        },
    )

    assert response.status_code == 500
    assert "Agent execution failed" in response.json()["detail"]