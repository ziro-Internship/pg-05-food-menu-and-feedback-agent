
import csv

from pathlib import Path

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

from app.graph import build_graph
from app.tools import example_tool


DATA_DIR = Path(__file__).resolve().parents[1] / "data"


class FeedbackTestLLM:
    """Fake LLM for testing the feedback approval workflow."""

    def bind_tools(self, tools):
        return self

    def invoke(self, messages):
        if isinstance(messages[-1], ToolMessage):
            return AIMessage(content="Feedback saved successfully.")

        return AIMessage(
            content="",
            tool_calls=[{
                "name": "submit_feedback",
                "args": {
                    "resident_id": RESIDENT_ID,
                    "daily_menu_id": MENU_ID,
                    "rating": 5,
                    "comment": "Good food quality"
                },
                "id": "feedback_test_1"
            }]
        )


def get_test_records():
    with open(DATA_DIR / "residents.csv", encoding="utf-8-sig", newline="") as file:
        resident = next(
            r for r in csv.DictReader(file)
            if r["status"].lower() == "active"
        )

    with open(DATA_DIR / "daily_menus.csv", encoding="utf-8-sig", newline="") as file:
        menu = next(csv.DictReader(file))

    return resident["id"], menu["id"]


RESIDENT_ID, MENU_ID = get_test_records()


def run(graph, thread, text):
    return graph.invoke(
        {"messages": [HumanMessage(content=text)]},
        {"configurable": {"thread_id": thread}}
    )


def test_risky_tool_waits_for_approval(tmp_path, monkeypatch):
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

    graph = build_graph(FeedbackTestLLM())

    out = run(graph, "t2", "Please submit my food feedback")

    assert out["pending_action"]["name"] == "submit_feedback"

    config = {"configurable": {"thread_id": "t2"}}

    graph.update_state(
        config,
        {"approved": True},
        as_node="agent"
    )

    out = graph.invoke(None, config)

    assert not out.get("pending_action")
    assert "Feedback saved successfully" in out["messages"][-1].content

    with feedback_file.open(encoding="utf-8", newline="") as file:
        records = list(csv.DictReader(file))

    assert len(records) == 1


def test_plain_question_gets_an_answer():
    from app.llm import OfflineLLM

    out = run(
        build_graph(OfflineLLM()),
        "t3",
        "Hello"
    )

    assert out["messages"][-1].content
