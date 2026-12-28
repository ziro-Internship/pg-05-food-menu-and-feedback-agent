
import csv

from app.tools import database_lookup
from app.tools.database_lookup import submit_feedback


def test_duplicate_feedback_is_rejected(tmp_path, monkeypatch):
    """Same resident cannot review the same meal twice."""

    # Save original data directory BEFORE redirecting.
    original_data_dir = database_lookup.DATA_DIR

    # Copy required files into temporary directory.
    for filename in ["residents.csv", "daily_menus.csv"]:
        source = original_data_dir / filename
        destination = tmp_path / filename

        assert source.exists(), f"Missing test data: {source}"

        destination.write_bytes(source.read_bytes())

    # Redirect application data to temporary directory.
    monkeypatch.setattr(database_lookup, "DATA_DIR", tmp_path)

    # Create empty feedback CSV.
    feedback_file = tmp_path / "food_feedback.csv"

    fieldnames = [
        "id",
        "resident_id",
        "daily_menu_id",
        "rating",
        "comment",
        "feedback_date",
    ]

    with open(feedback_file, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()

    # First submission should succeed.
    first_result = submit_feedback.invoke({
        "resident_id": "R0001",
        "daily_menu_id": "M0044",
        "rating": 4,
        "comment": "Testing duplicate protection."
    })

    assert "feedback submitted successfully" in first_result.lower()

    # Second submission should be rejected.
    second_result = submit_feedback.invoke({
        "resident_id": "R0001",
        "daily_menu_id": "M0044",
        "rating": 5,
        "comment": "Testing duplicate protection again."
    })

    assert "already submitted feedback" in second_result.lower()


def test_inactive_resident_feedback_is_rejected():
    """Inactive residents cannot submit feedback."""

    result = submit_feedback.invoke({
        "resident_id": "R0008",
        "daily_menu_id": "M0044",
        "rating": 4,
        "comment": "Testing inactive resident."
    })

    assert "inactive residents cannot submit feedback" in result.lower()


def test_invalid_rating_is_rejected():
    """Rating must be between 1 and 5."""

    result = submit_feedback.invoke({
        "resident_id": "R0001",
        "daily_menu_id": "M0044",
        "rating": 6,
        "comment": "Testing invalid rating."
    })

    assert "rating must be between 1 and 5" in result.lower()
