
"""Demo-only messaging tool for the PG Food Menu Agent."""

from langchain_core.tools import tool


@tool
def send_message(to: str, text: str) -> str:
    """Simulate sending a message to a PG resident or mess manager."""
    to = to.strip()
    text = text.strip()

    if not to or not text:
        return "Error: recipient and message are required."

    return f"(demo) message to {to}: {text}"
