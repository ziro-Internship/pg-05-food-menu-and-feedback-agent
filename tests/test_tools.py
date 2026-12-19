
import csv
import json
from pathlib import Path

import app.tools.example_tool as tools


DATA_DIR = Path(__file__).resolve().parents[1] / "data"


def read_first_record(filename):
    with open(
        DATA_DIR / filename,
        encoding="utf-8-sig",
        newline=""
    ) as file:
        return next(csv.DictReader(file))


def read_active_resident():
    with open(
        DATA_DIR / "residents.csv",
        encoding="utf-8-sig",
        newline=""
    ) as file:
        return next(
            resident
            for resident in csv.DictReader(file)
            if resident["status"].lower() == "active"
        )


# ---------------- GET MENU TESTS ----------------

def test_get_menu_returns_valid_menu():
    menu = read_first_record("daily_menus.csv")

    result = tools.get_menu.invoke({
        "menu_date": menu["menu_date"]
    })

    data = json.loads(result)

    assert isinstance(data, list)
    assert len(data) > 0
    assert all(item["date"] == menu["menu_date"] for item in data)


def test_get_menu_rejects_invalid_date():
    result = tools.get_menu.invoke({
        "menu_date": "invalid-date"
    })

    assert "Invalid date" in result


def test_get_menu_filters_by_meal_type():
    menu = read_first_record("daily_menus.csv")

    result = tools.get_menu.invoke({
        "menu_date": menu["menu_date"],
        "meal_type": menu["meal_type"]
    })

    data = json.loads(result)

    assert len(data) > 0
    assert all(
        item["meal_type"].lower() == menu["meal_type"].lower()
        for item in data
    )


# ---------------- SUBMIT FEEDBACK TESTS ----------------

def test_submit_feedback_saves_valid_feedback(tmp_path, monkeypatch):
    resident = read_active_resident()
    menu = read_first_record("daily_menus.csv")

    # Temporary CSV protects original feedback data.
    feedback_file = tmp_path / "food_feedback.csv"

    feedback_file.write_text(
        "id,resident_id,daily_menu_id,rating,comment,feedback_date\n",
        encoding="utf-8"
    )

    monkeypatch.setattr(
        tools,
        "FEEDBACK_FILE",
        feedback_file
    )

    result = tools.submit_feedback.invoke({
        "resident_id": resident["id"],
        "daily_menu_id": menu["id"],
        "rating": 5,
        "comment": "Good food quality"
    })

    data = json.loads(result)

    assert data["message"] == "Feedback submitted successfully."
    assert data["rating"] == 5
    assert data["resident_id"] == resident["id"]

    with feedback_file.open(
        encoding="utf-8",
        newline=""
    ) as file:
        records = list(csv.DictReader(file))

    assert len(records) == 1
    assert records[0]["comment"] == "Good food quality"


def test_submit_feedback_rejects_invalid_rating():
    result = tools.submit_feedback.invoke({
        "resident_id": "R001",
        "daily_menu_id": "DM001",
        "rating": 6,
        "comment": "Good food"
    })

    assert "Invalid rating" in result


def test_submit_feedback_rejects_empty_comment():
    result = tools.submit_feedback.invoke({
        "resident_id": "R001",
        "daily_menu_id": "DM001",
        "rating": 5,
        "comment": "   "
    })

    assert "Feedback comment cannot be empty" in result


# ---------------- FEEDBACK SUMMARY TESTS ----------------

def test_get_feedback_summary_returns_valid_summary():
    result = tools.get_feedback_summary.invoke({})

    data = json.loads(result)

    assert data["total_feedback"] > 0
    assert 1 <= data["average_rating"] <= 5
    assert "rating_distribution" in data
    assert "comments" in data


def test_get_feedback_summary_rejects_invalid_date():
    result = tools.get_feedback_summary.invoke({
        "start_date": "invalid-date"
    })

    assert "Invalid date" in result
