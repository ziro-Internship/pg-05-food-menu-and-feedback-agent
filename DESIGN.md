
# Agent Design – Food Menu & Feedback Agent

## Graph

The agent uses a LangGraph workflow with conditional routing and human-in-the-loop approval.

See [docs/architecture.md](docs/architecture.md).

## State

| Key | Description |
|---|---|
| messages | Conversation history |
| pending_action | Risky tool call waiting for approval |
| approved | Human authorization status |

Defined in `app/state.py`.

## Tools

The application includes database lookup, document retrieval, food search, calendar, messaging, and payment tools.

Tool registration is maintained in `app/tools/__init__.py`.

## Human Approval Points

The approval node checks the `NEEDS_APPROVAL` configuration.

Actions requiring authorization are held until a human approves them.

The system validates that the approved tool call matches the original pending action.

## What the Agent Must Never Do

- Execute protected actions without required approval.
- Execute a modified pending action.
- Reuse an approval for another action.
- Accept invalid feedback ratings.
- Accept duplicate resident feedback.
- Allow inactive residents to submit feedback.
- Expose API keys or sensitive configuration.

## Memory and Observability

- LangGraph MemorySaver maintains conversation checkpoints.
- Langfuse callback integration provides CLI execution tracing.
