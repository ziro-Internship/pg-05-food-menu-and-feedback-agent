
"""HTTP API for the Food Menu Agent."""

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from langchain_core.messages import (
    HumanMessage,
    AIMessage,
    RemoveMessage,
)
from pydantic import BaseModel, Field

from app.graph import build_graph, same_action

load_dotenv()

app = FastAPI(title="Agent API")
graph = build_graph()


class ChatIn(BaseModel):
    thread_id: str = Field(min_length=1, max_length=100)
    message: str = Field(min_length=1, max_length=4000)


class ApproveIn(BaseModel):
    thread_id: str = Field(min_length=1, max_length=100)
    approve: bool


@app.get("/health")
def health():
    return {"ok": True}


@app.post("/chat")
def chat(body: ChatIn):

    config = {
        "configurable": {
            "thread_id": body.thread_id
        }
    }

    out = graph.invoke(
        {"messages": [HumanMessage(content=body.message)]},
        config,
    )

    return {
        "reply": out["messages"][-1].content,
        "pending_action": out.get("pending_action"),
    }


def find_pending_tool_call(messages, pending):

    for message in reversed(messages):
        if not isinstance(message, AIMessage):
            continue

        for call in message.tool_calls:
            if same_action(call, pending):
                return message, call

    return None, None


@app.post("/approve")
def approve(body: ApproveIn):

    config = {
        "configurable": {
            "thread_id": body.thread_id
        }
    }

    snapshot = graph.get_state(config)
    values = snapshot.values or {}

    pending = values.get("pending_action")

    if not pending:
        raise HTTPException(
            status_code=409,
            detail="There is no pending action to approve or reject.",
        )

    messages = values.get("messages", [])

    tool_message, matching_call = find_pending_tool_call(
        messages,
        pending,
    )

    if tool_message is None or matching_call is None:
        raise HTTPException(
            status_code=409,
            detail="Pending tool call could not be verified.",
        )

    # Reject the action.
    if not body.approve:

        graph.update_state(
            config,
            {
                "messages": [
                    RemoveMessage(id=tool_message.id),
                    AIMessage(
                        content="The requested action was rejected. No action was executed."
                    ),
                ],
                "pending_action": None,
                "approved": False,
            },
        )

        return {
            "reply": "Okay, I won't do that.",
            "pending_action": None,
        }

    # Execute only the exact approved tool call.
    # Other calls in the same AI response are deliberately excluded.
    approved_message = tool_message.model_copy(
        update={
            "tool_calls": [matching_call]
        }
    )

    graph.update_state(
        config,
        {
            "messages": [approved_message],
            "approved": True,
        },
        as_node="approval",
    )

    out = graph.invoke(None, config)

    return {
        "reply": out["messages"][-1].content,
        "pending_action": out.get("pending_action"),
    }
