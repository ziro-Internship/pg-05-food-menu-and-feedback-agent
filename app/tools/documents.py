
"""Search PG information documents stored in data/documents."""

import json
from pathlib import Path

from langchain_core.tools import tool


DATA_DIR = Path(__file__).resolve().parents[2] / "data" / "documents"


@tool
def search_documents(query: str) -> str:
    """Search text and Markdown documents in the PG documents folder."""
    query = query.strip().lower()

    if not query:
        return "[]"

    if not DATA_DIR.exists():
        return "[]"

    results = []

    for file_path in DATA_DIR.iterdir():
        if not file_path.is_file() or file_path.suffix.lower() not in {".txt", ".md"}:
            continue

        try:
            content = file_path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            continue

        matching_lines = [
            line.strip()
            for line in content.splitlines()
            if query in line.lower()
        ]

        if matching_lines:
            results.append({
                "filename": file_path.name,
                "matches": matching_lines[:5],
            })

    return json.dumps(results, ensure_ascii=False)
