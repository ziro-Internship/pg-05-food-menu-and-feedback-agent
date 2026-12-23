
import json

from app.tools import documents


def test_search_documents(tmp_path, monkeypatch):
    document_folder = tmp_path / "documents"
    document_folder.mkdir()

    document = document_folder / "pg_rules.txt"
    document.write_text(
        """1. Eligibility
- Only active PG residents can submit food feedback.

2. Feedback Submission
- Residents can submit food feedback daily.
- Explicit user approval is required before submission.
""",
        encoding="utf-8",
    )

    monkeypatch.setattr(documents, "DATA_DIR", document_folder)

    result = documents.search_documents.invoke({
        "query": "food feedback"
    })

    assert "pg_rules.txt" in result
    assert "food feedback" in result.lower()


def test_search_documents_empty_query():
    assert documents.search_documents.invoke({"query": " "}) == "[]"


def test_search_documents_no_match(tmp_path, monkeypatch):
    monkeypatch.setattr(documents, "DATA_DIR", tmp_path)

    result = documents.search_documents.invoke({
        "query": "unknown topic"
    })

    assert result == "[]"


def test_feedback_approval_rule(tmp_path, monkeypatch):
    document_folder = tmp_path / "documents"
    document_folder.mkdir()

    document = document_folder / "pg_guidelines.txt"
    document.write_text(
        """3. Feedback Submission
- Explicit user approval is required before submitting feedback.
""",
        encoding="utf-8",
    )

    monkeypatch.setattr(documents, "DATA_DIR", document_folder)

    result = documents.search_documents.invoke({
        "query": "feedback approval"
    })

    data = json.loads(result)

    assert len(data) == 1
    assert data[0]["filename"] == "pg_guidelines.txt"

    retrieved_text = str(data).lower()

    assert "explicit user approval" in retrieved_text


def test_weekly_menu_approval_rule(tmp_path, monkeypatch):
    document_folder = tmp_path / "documents"
    document_folder.mkdir()

    document = document_folder / "pg_guidelines.txt"
    document.write_text(
        """6. Weekly Menu Planning and Approval
- The weekly menu is only a proposal.
- Authorized PG management must approve the menu before publishing.
""",
        encoding="utf-8",
    )

    monkeypatch.setattr(documents, "DATA_DIR", document_folder)

    result = documents.search_documents.invoke({
        "query": "weekly menu approval"
    })

    data = json.loads(result)

    assert len(data) == 1

    retrieved_text = str(data).lower()

    assert "weekly menu" in retrieved_text
    assert "approve" in retrieved_text


def test_retrieval_includes_source_line_numbers(tmp_path, monkeypatch):
    document_folder = tmp_path / "documents"
    document_folder.mkdir()

    document = document_folder / "pg_guidelines.txt"
    document.write_text(
        """1. Feedback
- Residents can submit food feedback daily.
""",
        encoding="utf-8",
    )

    monkeypatch.setattr(documents, "DATA_DIR", document_folder)

    result = documents.search_documents.invoke({
        "query": "food feedback"
    })

    data = json.loads(result)

    assert data
    assert data[0]["matches"]
    assert data[0]["matches"][0]["matches"]
    assert "line" in data[0]["matches"][0]["matches"][0]
