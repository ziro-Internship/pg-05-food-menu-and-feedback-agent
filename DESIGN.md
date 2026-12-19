# Food Menu & Feedback Agent – Agent Design (Day 5)

## 1. Project Overview

**Agent Name:** Food Menu & Feedback Agent

**Users:** PG Residents and Mess Managers.

**Purpose:** Help PG residents check daily food menus, submit food feedback, and allow mess managers to review feedback summaries.

The agent uses LangGraph to manage conversations, select tools, execute actions, and handle human approval for sensitive operations.

## 2. Graph Architecture

The agent follows this workflow:

```mermaid
flowchart TD
    A([START]) --> B[Agent / LLM]
    B --> C{Tool call?}
    C -->|No| H([END])
    C -->|Yes| D[Approval Node]
    D --> E{Needs approval?}
    E -->|Yes, not approved| F[Save Pending Action]
    F --> H
    E -->|No or approved| G[ToolNode]
    G --> B
```

### Graph Nodes

| Node | Responsibility |
|---|---|
| agent | Reads user messages and decides whether to answer or call a tool. |
| approval | Checks whether the requested tool requires human approval. |
| tools | Executes the requested tools using LangGraph ToolNode. |

### Graph Edges and Routing

- START → agent: Starts the agent workflow.
- agent → END: When no tool call is required.
- agent → approval: When the LLM requests a tool.
- approval → END: When a risky action is waiting for approval.
- approval → tools: When the action is allowed.
- tools → agent: Returns tool results to the agent for the next response.

## 3. Agent State

The agent uses `AgentState` defined in `app/state.py`.

| State Key | Type | Purpose |
|---|---|---|
| messages | list[BaseMessage] | Stores conversation history. |
| pending_action | dict or None | Stores a risky tool call waiting for human approval. |
| approved | bool | Indicates whether a human has approved the pending action. |

### State Management

- `add_messages` appends new messages to the conversation.
- `pending_action` stores the action waiting for human approval.
- `approved` is updated when a human approves an action.
- `MemorySaver` saves graph state between interactions using a thread ID.

## 4. Available Tools

The tools are registered in `app/tools/__init__.py`.

| Tool | Purpose | Approval Required |
|---|---|---|
| get_menu | Retrieves food menu information. | No |
| submit_feedback | Submits resident food feedback. | Yes |
| get_feedback_summary | Retrieves food feedback summaries. | No |

### Tool Approval Configuration

The `NEEDS_APPROVAL` set currently contains:

- `submit_feedback`

This means the agent checks for human approval before executing this tool.

## 5. Conditional Routing

The agent uses conditional edges to decide the next step.

1. The user sends a message.
2. The agent processes the message using the LLM.
3. If a direct answer is possible, the workflow ends.
4. If a tool is required, the workflow moves to the approval node.
5. The approval node checks the requested tool.
6. If human approval is required and missing, the action is stored in `pending_action`.
7. If approval is granted or not required, the tool executes.
8. The result returns to the agent.
9. The agent generates the final response.

## 6. Human Approval Points

Human approval is required before executing:

**submit_feedback**

Reason:
- It modifies stored feedback data.
- It should not be submitted without authorization.
- A human must approve the pending action before execution.

### Approval Workflow

- The agent identifies a risky tool call.
- The approval node checks the approval status.
- If approval is missing, the graph stops with a pending action.
- The CLI asks the human to approve or cancel.
- If approved, the graph continues and executes the tool.
- If rejected, the pending action is cleared.

## 7. What the Agent Must Never Do

1. Never invent food records, names, numbers, or prices.
2. Never provide false menu or feedback information.
3. Never submit feedback without required approval.
4. Never make up financial calculations.
5. Never share private resident information without authorization.
6. Never claim an action succeeded if it failed.
7. If information is unavailable, clearly say so and suggest the next step.

## 8. System Instructions

The agent follows the instructions defined in `app/prompts/system.md`.

Main rules:
- Use tools to retrieve information.
- Never invent records or prices.
- Wait for approval before sensitive actions.
- Explain uncertainty honestly.
- Keep responses short and simple.

## 9. Technologies Used

- Python
- LangGraph
- LangChain
- LLM with tool-calling support
- TypedDict for agent state
- MemorySaver for graph checkpointing

## 10. Conclusion

The Food Menu & Feedback Agent uses LangGraph to manage conversations, retrieve menu information, collect resident feedback, and generate feedback summaries.

Conditional routing determines which tools are executed, while human approval provides an additional control before sensitive data-modifying actions.

The design makes the agent more structured, controlled, and reliable.