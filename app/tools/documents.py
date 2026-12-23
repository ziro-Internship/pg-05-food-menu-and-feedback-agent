
"""Search PG information documents using lightweight ranked retrieval."""

import json
import re
from pathlib import Path

from langchain_core.tools import tool


DATA_DIR = Path(__file__).resolve().parents[2] / "data" / "documents"

STOP_WORDS = {
    "the", "and", "for", "are", "you", "can", "what", "how",
    "does", "do", "is", "a", "an", "of", "to", "in", "on",
    "about", "please", "tell", "me", "pg",
}

BROAD_DOCUMENT_TERMS = {
    "rule", "rules", "guideline", "guidelines",
    "policy", "policies", "document", "documents",
}


def _normalize_word(word: str) -> str:
    """Normalize simple plural forms for better matching."""
    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"

    if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
        return word[:-1]

    return word


def _tokens(text: str) -> set[str]:
    """Return normalized lowercase words from text."""
    words = re.findall(r"[a-z0-9]+", text.lower())

    return {
        _normalize_word(word)
        for word in words
        if word not in STOP_WORDS and len(word) > 1
    }


@tool
def search_documents(query: str) -> str:
    """Search PG text and Markdown documents for relevant information."""

    query = query.strip()

    if not query:
        return "[]"

    if not DATA_DIR.exists():
        return "[]"

    query_words = _tokens(query)
    broad_search = bool(query_words & BROAD_DOCUMENT_TERMS)

    results = []

    for file_path in sorted(DATA_DIR.iterdir()):
        if not file_path.is_file():
            continue

        if file_path.suffix.lower() not in {".txt", ".md"}:
            continue

        try:
            content = file_path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            continue

        lines = content.splitlines()
        ranked_lines = []

        for line_number, line in enumerate(lines, start=1):
            line = line.strip()

            if not line:
                continue

            line_words = _tokens(line)
            matched_words = query_words & line_words
            score = len(matched_words)

            if score > 0:
                ranked_lines.append({
                    "line": line_number,
                    "text": line,
                    "score": score,
                })

        # A broad request such as "PG guidelines" should
        # provide document context instead of returning
        # unrelated zero-score matches as search results.
        if broad_search and not ranked_lines:
            for line_number, line in enumerate(lines, start=1):
                line = line.strip()

                if line:
                    ranked_lines.append({
                        "line": line_number,
                        "text": line,
                        "score": 0,
                    })

        ranked_lines.sort(
            key=lambda item: (-item["score"], item["line"])
        )

        if ranked_lines:
            limit = 20 if broad_search else 5

            results.append({
                "filename": file_path.name,
                "matches": ranked_lines[:limit],
            })

    return json.dumps(results, ensure_ascii=False)
