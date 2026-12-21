
from app.tools import documents


def test_search_documents(tmp_path, monkeypatch):
    document_folder = tmp_path / "documents"
    document_folder.mkdir()

    document = document_folder / "pg_rules.txt"
    document.write_text(
        "Residents should provide food feedback every day.",
        encoding="utf-8"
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
