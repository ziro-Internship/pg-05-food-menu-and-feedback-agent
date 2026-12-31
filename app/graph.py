
"""LangGraph workflow with human-in-the-loop approval and Langfuse tracing."""

from pathlib import Path

from dotenv import load_dotenv
from langfuse import get_client
from langfuse.langchain import CallbackHandler

from langchain_core.messages import AIMessage, SystemMessage, HumanMessage

from langgraph.graph import StateGraph, START, END
from langgraph.prebuilt import ToolNode
from langgraph.checkpoint.memory import MemorySaver

from app.state import AgentState
from app.llm import get_llm
from app.tools import TOOLS, NEEDS_APPROVAL


# ---------------- ACTION MATCHING ----------------

def same_action(call, pending):
    """Verify that a tool call matches the exact pending action."""

    if not isinstance(call, dict) or not isinstance(pending, dict):
        return False

    return (
        bool(call.get("id"))
        and call.get("id") == pending.get("id")
        and call.get("name") == pending.get("name")
        and call.get("args", {}) == pending.get("args", {})
    )


# ---------------- BUILD GRAPH ----------------

def build_graph(llm=None, checkpointer=None):

    prompt_path = Path(__file__).parent / "prompts" / "system.md"

    if not prompt_path.exists():
        raise FileNotFoundError(
            f"System prompt not found: {prompt_path}"
        )

    system_prompt = prompt_path.read_text(encoding="utf-8")

    model = (llm or get_llm()).bind_tools(TOOLS)

    # ---------------- AGENT NODE ----------------

    def agent(state: AgentState):

        recent_messages = state["messages"][-10:]

        messages = [
            SystemMessage(content=system_prompt),
            *recent_messages,
        ]

        reply = model.invoke(messages)

        return {"messages": [reply]}

    # ---------------- ROUTE AFTER AGENT ----------------

    def after_agent(state: AgentState):

        last = state["messages"][-1]

        if isinstance(last, AIMessage) and last.tool_calls:
            return "approval"

        return END

    # ---------------- APPROVAL NODE ----------------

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

    # ---------------- ROUTE AFTER APPROVAL ----------------

    def after_approval(state: AgentState):

        if state.get("approved") is True:
            return "tools"

        return END

    # ---------------- TOOL EXECUTION ----------------

    tool_node = ToolNode(TOOLS)

    def execute_tools(state: AgentState):

        result = tool_node.invoke(state)

        return {
            **result,
            "approved": False,
            "pending_action": None,
        }

    # ---------------- BUILD LANGGRAPH ----------------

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


# ---------------- CLI TEST WITH LANGFUSE ----------------

if __name__ == "__main__":

    load_dotenv()

    # Initialize Langfuse client.
    langfuse = get_client()

    # Create Langfuse callback handler.
    langfuse_handler = CallbackHandler()

    graph = build_graph()

    # Add Langfuse tracing to graph execution.
    config = {
        "configurable": {
            "thread_id": "cli"
        },
        "callbacks": [langfuse_handler],
    }

    print("\nFood Menu & Feedback Agent")
    print("Langfuse tracing enabled.")
    print("Type a message (Ctrl+C to stop).")

    try:

        while True:

            user_input = input("\nYou: ").strip()

            if not user_input:
                continue

            out = graph.invoke(
                {
                    "messages": [
                        HumanMessage(content=user_input)
                    ]
                },
                config=config,
            )

            # Check whether approval is required.
            if out.get("pending_action"):

                print(
                    "\nNeeds your approval:",
                    out["pending_action"],
                )

                choice = input(
                    "Approve? (y/n): "
                ).strip().lower()

                if choice == "y":

                    graph.update_state(
                        config,
                        {"approved": True},
                        as_node="agent",
                    )

                    # Resume with the same tracing configuration.
                    out = graph.invoke(
                        None,
                        config=config,
                    )

                else:

                    graph.update_state(
                        config,
                        {
                            "pending_action": None,
                            "approved": False,
                        },
                    )

                    print(
                        "Action rejected. Nothing was executed."
                    )

                    langfuse.flush()
                    continue

            print("\nAgent:", out["messages"][-1].content)

            # Send pending trace data to Langfuse.
            langfuse.flush()

    except KeyboardInterrupt:

        print("\nStopping Food Menu & Feedback Agent.")

    finally:

        # Ensure remaining trace data is sent.
        langfuse.flush()
        print("Langfuse tracing completed.")
