
"""Search PG information documents using lightweight ranked retrieval."""

import json
import re
from pathlib import Path

from langchain_core.tools import tool


DATA_DIR = Path(__file__).resolve().parents[2] / "data" / "documents"

STOP_WORDS = {
    "the", "and", "for", "are", "you", "can", "what", "how",
    "does", "do", "is", "a", "an", "of", "to", "in", "on",
    "about", "please", "tell", "me", "pg", "who", "which",
    "would", "could", "should", "submit", "submitting",
}

BROAD_DOCUMENT_TERMS = {
    "rule", "rules", "guideline", "guidelines",
    "policy", "policies", "document", "documents",
}

MAX_RESULTS = 5


def _normalize_word(word: str) -> str:
    """Normalize simple plural forms."""
    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"

    if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
        return word[:-1]

    return word


def _tokens(text: str) -> set[str]:
    """Return normalized lowercase words."""
    words = re.findall(r"[a-z0-9]+", text.lower())

    return {
        _normalize_word(word)
        for word in words
        if word not in STOP_WORDS and len(word) > 1
    }


def _build_sections(lines: list[str]) -> list[dict]:
    """Group document lines into meaningful sections."""

    sections = []
    current_section = []
    current_heading = "General Information"
    start_line = 1

    for line_number, raw_line in enumerate(lines, start=1):
        line = raw_line.strip()

        if not line:
            continue

        is_heading = (
            line.startswith("#")
            or bool(re.match(r"^\d+\.\s+", line))
            or (
                line.isupper()
                and len(line.split()) <= 10
            )
        )

        if is_heading and current_section:
            sections.append({
                "heading": current_heading,
                "start_line": start_line,
                "text": current_section,
            })

            current_section = []
            current_heading = line.lstrip("# ").strip()
            start_line = line_number

        elif is_heading:
            current_heading = line.lstrip("# ").strip()
            start_line = line_number

        else:
            current_section.append({
                "line": line_number,
                "text": line,
            })

    if current_section:
        sections.append({
            "heading": current_heading,
            "start_line": start_line,
            "text": current_section,
        })

    return sections


def _rank_section(section: dict, query_words: set[str]) -> dict:
    """Calculate relevance score for a document section."""

    heading_words = _tokens(section["heading"])

    heading_matches = query_words & heading_words

    scored_lines = []
    total_score = 0

    for item in section["text"]:
        line_words = _tokens(item["text"])
        matched_words = query_words & line_words

        if not matched_words:
            continue

        score = len(matched_words)

        # Heading matches improve section relevance.
        score += len(heading_matches) * 2

        scored_lines.append({
            "line": item["line"],
            "text": item["text"],
            "score": score,
        })

        total_score += score

    return {
        "heading": section["heading"],
        "score": total_score,
        "matches": scored_lines,
    }


@tool
def search_documents(query: str) -> str:
    """Search PG documents using section-based ranked retrieval."""

    query = query.strip()

    if not query or not DATA_DIR.exists():
        return "[]"

    query_words = _tokens(query)

    if not query_words:
        return "[]"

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

        sections = _build_sections(content.splitlines())

        ranked_sections = []

        for section in sections:
            ranked = _rank_section(section, query_words)

            if ranked["matches"]:
                ranked_sections.append(ranked)

        ranked_sections.sort(
            key=lambda item: -item["score"]
        )

        if broad_search and not ranked_sections:
            ranked_sections = [{
                "heading": section["heading"],
                "score": 0,
                "matches": [
                    {
                        "line": item["line"],
                        "text": item["text"],
                        "score": 0,
                    }
                    for item in section["text"]
                ],
            } for section in sections[:MAX_RESULTS]]

        if ranked_sections:
            selected = ranked_sections[:MAX_RESULTS]

            results.append({
                "filename": file_path.name,
                "matches": selected,
            })

    return json.dumps(results, ensure_ascii=False)
