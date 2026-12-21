
"""Example lookup tool. Messaging is implemented in messaging.py."""

import json
from pathlib import Path

from langchain_core.tools import tool

from app.tools.messaging import send_message

DATA_FILE = Path(__file__).resolve().parents[2] / "data" / "sample.json"


def _records() -> list[dict]:
    if not DATA_FILE.exists():
        return []

    return json.loads(DATA_FILE.read_text(encoding="utf-8"))


@tool
def lookup_record(query: str) -> str:
    """Find records whose name or city contains the query."""

    q = query.strip().lower()

    if not q:
        return "[]"

    hits = [
        record for record in _records()
        if q in record.get("name", "").lower()
        or q in record.get("city", "").lower()
    ]

    return json.dumps(hits[:5], ensure_ascii=False)
