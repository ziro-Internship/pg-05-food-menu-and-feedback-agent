
# Food Menu & Feedback Agent – System Architecture

## 1. Overview

The application uses LangGraph to coordinate an AI agent, application tools, and human approval workflows.

## 2. Architecture Diagram

```mermaid
flowchart TD
    A([START])
    B[Agent Node]
    C{Tool call required?}
    D[Approval Node]
    E{Does tool need approval?}
    F[Set pending action]
    G[Human reviews action]
    H{Exact action approved?}
    I[ToolNode Execution]
    J[Update conversation state]
    K([END])

    A --> B
    B --> C
    C -->|No| K
    C -->|Yes| D
    D --> E
    E -->|No| I
    E -->|Yes| F
    F --> G
    G -->|Approve| H
    G -->|Reject| K
    H -->|Yes| I
    H -->|No| K
    I --> J
    J --> B
```

## 3. Main Components

| Component | Responsibility |
|---|---|
| Agent Node | Processes user messages and selects tools |
| Approval Node | Checks whether a tool requires authorization |
| ToolNode | Executes authorized tool calls |
| AgentState | Maintains messages and approval information |
| MemorySaver | Maintains conversation state using checkpoints |
| Langfuse | Traces CLI agent executions |

## 4. Agent State

The application maintains the following state:

- `messages`: Conversation history.
- `pending_action`: Risky action waiting for approval.
- `approved`: Human authorization status.

The state is defined in `app/state.py`.

## 5. Available Tool Categories

The application includes:

- Database lookup
- Document retrieval
- Food search
- Calendar operations
- Messaging
- Payment simulation

Tool registration and approval configuration are maintained in `app/tools/__init__.py`.

## 6. Human-in-the-Loop Approval

The approval node checks the `NEEDS_APPROVAL` configuration.

When a tool requires approval:

1. The proposed tool call is stored as a pending action.
2. The workflow waits for human authorization.
3. The approved action is checked against the original pending action.
4. Authorized actions proceed to tool execution.
5. Rejected actions are not executed.

## 7. Conversation Memory

LangGraph `MemorySaver` provides checkpoint-based conversation state.

Conversation threads use a thread ID to maintain their context.

## 8. Observability

Langfuse callback integration is used in the CLI workflow to trace agent execution.

## 9. Source Files

- `app/graph.py`
- `app/state.py`
- `app/llm.py`
- `app/tools/`
- `app/api.py`
