
import csv
import json
from pathlib import Path

from app.tools.database_lookup import lookup_menu, lookup_feedback

DATA_DIR = Path(__file__).resolve().parents[1] / "data"


def read_csv(filename):
    with open(DATA_DIR / filename, encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def test_lookup_menu_by_date():
    menus = read_csv("daily_menus.csv")
    assert menus, "Daily menu dataset should not be empty"

    date = menus[0]["menu_date"]

    result = json.loads(
        lookup_menu.invoke({"menu_date": date})
    )

    assert result
    assert all(menu["menu_date"] == date for menu in result)
    assert "food_items" in result[0]


def test_lookup_menu_by_meal_type():
    menus = read_csv("daily_menus.csv")
    meal_type = menus[0]["meal_type"]

    result = json.loads(
        lookup_menu.invoke({"meal_type": meal_type})
    )

    assert result
    assert all(
        menu["meal_type"].lower() == meal_type.lower()
        for menu in result
    )


def test_lookup_menu_without_filters():
    assert lookup_menu.invoke({}) == "[]"


def test_lookup_feedback_by_menu():
    feedback = read_csv("food_feedback.csv")
    assert feedback, "Feedback dataset should not be empty"

    menu_id = feedback[0]["daily_menu_id"]

    result = json.loads(
        lookup_feedback.invoke({"menu_id": menu_id})
    )

    assert result
    assert all(
        item["daily_menu_id"] == menu_id
        for item in result
    )


def test_lookup_feedback_without_filters():
    assert lookup_feedback.invoke({}) == "[]"
