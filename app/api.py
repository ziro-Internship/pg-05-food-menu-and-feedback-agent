
"""HTTP API for the Food Menu Agent with Langfuse tracing."""

from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from langchain_core.messages import (
    HumanMessage,
    AIMessage,
    ToolMessage,
    RemoveMessage,
)

from langfuse import get_client
from langfuse.langchain import CallbackHandler

from pydantic import BaseModel, Field

from app.graph import build_graph, same_action


# ---------------- LOAD ENVIRONMENT ----------------

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


# ---------------- INITIALIZE LANGFUSE ----------------

langfuse = get_client()
langfuse_handler = CallbackHandler()


def get_trace_config(thread_id: str, run_name: str):
    """Create a LangGraph config with Langfuse tracing enabled."""

    return {
        "configurable": {
            "thread_id": thread_id
        },
        "callbacks": [langfuse_handler],
        "run_name": run_name,
        "metadata": {
            "langfuse_session_id": thread_id,
            "langfuse_tags": ["food-menu-agent", "fastapi"],
        },
    }


# ---------------- APPLICATION LIFESPAN ----------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Manage application startup and shutdown.

    Langfuse events are flushed when the application shuts down.
    """

    try:
        yield

    finally:
        langfuse.flush()


# ---------------- CREATE FASTAPI APP ----------------

app = FastAPI(
    title="Food Menu Agent API",
    lifespan=lifespan,
)


# ---------------- CORS CONFIGURATION ----------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------- BUILD AGENT ----------------

graph = build_graph()


# ---------------- STATIC FRONTEND ----------------

STATIC_DIR = BASE_DIR / "static"

app.mount(
    "/static",
    StaticFiles(directory=str(STATIC_DIR)),
    name="static",
)


# ---------------- HOME PAGE ----------------

@app.get("/")
def home():
    return FileResponse(STATIC_DIR / "index.html")


# ---------------- REQUEST SCHEMAS ----------------

class ChatIn(BaseModel):
    thread_id: str = Field(min_length=1, max_length=100)
    message: str = Field(min_length=1, max_length=4000)


class ApproveIn(BaseModel):
    thread_id: str = Field(min_length=1, max_length=100)
    approve: bool


# ---------------- HEALTH CHECK ----------------

@app.get("/health")
def health():
    return {"ok": True}


# ---------------- RESPONSE HELPER ----------------

def get_response(messages):
    """Return the latest assistant response or tool result."""

    for message in reversed(messages):
        if isinstance(message, AIMessage) and message.content:
            return message.content

    for message in reversed(messages):
        if isinstance(message, ToolMessage):
            return message.content

    return ""


# ---------------- CHAT ENDPOINT ----------------

@app.post("/chat")
def chat(body: ChatIn):

    config = get_trace_config(
        body.thread_id,
        "food-menu-chat",
    )

    try:
        out = graph.invoke(
            {
                "messages": [
                    HumanMessage(content=body.message)
                ]
            },
            config=config,
        )

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Agent execution failed: {str(exc)}",
        ) from exc

    finally:
        langfuse.flush()

    return {
        "reply": get_response(out.get("messages", [])),
        "pending_action": out.get("pending_action"),
    }


# ---------------- APPROVAL HELPER ----------------

def find_pending_tool_call(messages, pending):
    """Find the exact tool call matching the pending action."""

    for message in reversed(messages):

        if not isinstance(message, AIMessage):
            continue

        for call in message.tool_calls:

            if same_action(call, pending):
                return message, call

    return None, None


# ---------------- APPROVAL ENDPOINT ----------------

@app.post("/approve")
def approve(body: ApproveIn):

    config = get_trace_config(
        body.thread_id,
        "food-menu-approved-action",
    )

    snapshot = graph.get_state(config)

    if not snapshot or not snapshot.values:
        raise HTTPException(
            status_code=409,
            detail="There is no pending action to approve or reject.",
        )

    values = snapshot.values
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

    # ---------------- REJECT ACTION ----------------

    if not body.approve:

        graph.update_state(
            config,
            {
                "messages": [
                    RemoveMessage(id=tool_message.id),
                    AIMessage(
                        content=(
                            "The requested action was rejected. "
                            "No action was executed."
                        )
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

    # ---------------- APPROVE ACTION ----------------

    approved_message = tool_message.model_copy(
        update={
            "tool_calls": [matching_call]
        }
    )

    graph.update_state(
        config,
        {
            "messages": [approved_message],
            "pending_action": None,
            "approved": True,
        },
        as_node="approval",
    )

    try:
        out = graph.invoke(
            None,
            config=config,
        )

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Approved action execution failed: {str(exc)}",
        ) from exc

    finally:
        langfuse.flush()

    reply = get_response(out.get("messages", []))

    return {
        "reply": reply,
        "pending_action": out.get("pending_action"),
    }
