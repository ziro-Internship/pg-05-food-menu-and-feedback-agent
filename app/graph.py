
"""LangGraph workflow with human-in-the-loop approval."""

from pathlib import Path

from langchain_core.messages import AIMessage, SystemMessage
from langgraph.graph import StateGraph, START, END
from langgraph.prebuilt import ToolNode
from langgraph.checkpoint.memory import MemorySaver

from app.state import AgentState
from app.llm import get_llm
from app.tools import TOOLS, NEEDS_APPROVAL


def same_action(first, second):
    """Verify that the approved action matches the pending tool call."""
    if not isinstance(first, dict) or not isinstance(second, dict):
        return False

    return (
        bool(first.get("id"))
        and first.get("id") == second.get("id")
        and first.get("name") == second.get("name")
        and first.get("args") == second.get("args")
    )


def build_graph(llm=None, checkpointer=None):

    prompt_path = Path(__file__).parent / "prompts" / "system.md"

    if not prompt_path.exists():
        raise FileNotFoundError(
            f"System prompt not found: {prompt_path}"
        )

    system_prompt = prompt_path.read_text(encoding="utf-8")

    model = (llm or get_llm()).bind_tools(TOOLS)

    def agent(state: AgentState):
        recent_messages = state["messages"][-10:]

        messages = [
            SystemMessage(content=system_prompt),
            *recent_messages,
        ]

        reply = model.invoke(messages)

        return {"messages": [reply]}

    def after_agent(state: AgentState):
        last = state["messages"][-1]

        if isinstance(last, AIMessage) and last.tool_calls:
            return "approval"

        return END

    def approval(state: AgentState):

        last = state["messages"][-1]

        risky_calls = [
            call
            for call in last.tool_calls
            if call["name"] in NEEDS_APPROVAL
        ]

        if not risky_calls:
            return {
                "pending_action": None,
                "approved": True,
            }

        current_action = risky_calls[0]
        pending_action = state.get("pending_action")

        if (
            state.get("approved") is True
            and same_action(pending_action, current_action)
        ):
            return {
                "pending_action": None,
                "approved": True,
            }

        return {
            "pending_action": current_action,
            "approved": False,
        }

    def after_approval(state: AgentState):
        if state.get("approved") is True:
            return "tools"

        return END

    tool_node = ToolNode(TOOLS)

    def execute_tools(state: AgentState):
        result = tool_node.invoke(state)

        return {
            **result,
            "approved": False,
            "pending_action": None,
        }

    graph = StateGraph(AgentState)

    graph.add_node("agent", agent)
    graph.add_node("approval", approval)
    graph.add_node("tools", execute_tools)

    graph.add_edge(START, "agent")

    graph.add_conditional_edges(
        "agent",
        after_agent,
        ["approval", END],
    )

    graph.add_conditional_edges(
        "approval",
        after_approval,
        ["tools", END],
    )

    graph.add_edge("tools", "agent")

    return graph.compile(
        checkpointer=checkpointer or MemorySaver()
    )
