
"""Demo calendar tools for PG events."""

import json
from langchain_core.tools import tool


DEMO_EVENTS = [
    {
        "event_id": "EVT001",
        "title": "Monthly PG Meeting",
        "date": "2026-12-25",
        "event_type": "meeting",
    },
    {
        "event_id": "EVT002",
        "title": "Menu Feedback Review",
        "date": "2026-12-26",
        "event_type": "food",
    },
]


@tool
def list_events(date: str = "", event_type: str = "") -> str:
    """List demo PG calendar events. Optional filters: date and event type."""
    date = date.strip()
    event_type = event_type.strip().lower()

    results = [
        event for event in DEMO_EVENTS
        if (not date or event["date"] == date)
        and (not event_type or event["event_type"] == event_type)
    ]

    return json.dumps(results)


@tool
def schedule_event(title: str, date: str, event_type: str = "general") -> str:
    """Simulate scheduling a PG event. This does not modify an external calendar."""
    title = title.strip()
    date = date.strip()
    event_type = event_type.strip().lower()

    if not title or not date:
        return json.dumps({"error": "Title and date are required."})

    return json.dumps({
        "event_id": "EVT-DEMO",
        "title": title,
        "date": date,
        "event_type": event_type or "general",
        "status": "simulated",
        "message": "Demo event only. No external calendar was updated.",
    })
