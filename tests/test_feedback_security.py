
import csv

from pathlib import Path

from app.tools.database_lookup import submit_feedback


def test_duplicate_feedback_is_rejected():
    """Same resident cannot review the same meal twice."""

    result = submit_feedback.invoke({
        "resident_id": "R0001",
        "daily_menu_id": "M0044",
        "rating": 4,
        "comment": "Testing duplicate protection."
    })

    assert "already submitted feedback" in result.lower()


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
