
import csv

from pathlib import Path

from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage, ToolMessage

import app.api as api
from app.graph import build_graph
from app.tools import example_tool


DATA_DIR = Path(__file__).resolve().parents[1] / "data"


def get_test_records():
    with open(DATA_DIR / "residents.csv", encoding="utf-8-sig", newline="") as file:
        resident = next(
            r for r in csv.DictReader(file)
            if r["status"].lower() == "active"
        )

    with open(DATA_DIR / "daily_menus.csv", encoding="utf-8-sig", newline="") as file:
        menu = next(csv.DictReader(file))

    return resident["id"], menu["id"]


class FeedbackTestLLM:
    def bind_tools(self, tools):
        return self

    def invoke(self, messages):
        if isinstance(messages[-1], ToolMessage):
            return AIMessage(content="Feedback saved successfully.")

        resident_id, menu_id = get_test_records()

        return AIMessage(
            content="",
            tool_calls=[{
                "name": "submit_feedback",
                "args": {
                    "resident_id": resident_id,
                    "daily_menu_id": menu_id,
                    "rating": 5,
                    "comment": "Good food quality"
                },
                "id": "api_feedback_test"
            }]
        )


def test_health():
    assert api.app is not None
    assert TestClient(api.app).get("/health").json() == {"ok": True}


def test_chat_and_approve(tmp_path, monkeypatch):
    feedback_file = tmp_path / "food_feedback.csv"

    feedback_file.write_text(
        "id,resident_id,daily_menu_id,rating,comment,feedback_date\n",
        encoding="utf-8"
    )

    monkeypatch.setattr(
        example_tool,
        "FEEDBACK_FILE",
        feedback_file
    )

    monkeypatch.setattr(
        api,
        "graph",
        build_graph(FeedbackTestLLM())
    )

    client = TestClient(api.app)

    response = client.post(
        "/chat",
        json={
            "thread_id": "api1",
            "message": "Please submit my food feedback"
        }
    )

    data = response.json()

    assert data["pending_action"]["name"] == "submit_feedback"

    response = client.post(
        "/approve",
        json={
            "thread_id": "api1",
            "approve": True
        }
    )

    data = response.json()

    assert "Feedback saved successfully" in data["reply"]
    assert data["pending_action"] is None

    with feedback_file.open(encoding="utf-8", newline="") as file:
        records = list(csv.DictReader(file))

    assert len(records) == 1
