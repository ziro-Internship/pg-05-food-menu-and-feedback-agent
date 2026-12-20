
"""Read-only database lookup tools for PG food menus and feedback."""

import csv
import json
from pathlib import Path

from langchain_core.tools import tool

DATA_DIR = Path(__file__).resolve().parents[2] / "data"


def _read_csv(filename: str) -> list[dict]:
    """Read records from an existing CSV file."""
    file_path = DATA_DIR / filename

    if not file_path.exists():
        return []

    with file_path.open("r", encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def _json(data: list[dict]) -> str:
    return json.dumps(data, ensure_ascii=False)


@tool
def lookup_menu(menu_date: str = "", meal_type: str = "") -> str:
    """Find daily menus by date and/or meal type, including their food items.

    Use date format YYYY-MM-DD. At least one filter is required.
    """
    menu_date = menu_date.strip()
    meal_type = meal_type.strip().lower()

    if not menu_date and not meal_type:
        return "[]"

    menus = _read_csv("daily_menus.csv")
    menu_items = _read_csv("daily_menu_items.csv")
    foods = _read_csv("food_items.csv")

    food_lookup = {food["id"]: food for food in foods}

    results = []

    for menu in menus:
        if menu_date and menu["menu_date"] != menu_date:
            continue

        if meal_type and menu["meal_type"].lower() != meal_type:
            continue

        items = []

        for menu_item in menu_items:
            if menu_item["daily_menu_id"] == menu["id"]:
                food = food_lookup.get(menu_item["food_item_id"])

                if food:
                    items.append(food)

        results.append({
            **menu,
            "food_items": items
        })

    return _json(results)


@tool
def lookup_feedback(menu_id: str = "", menu_date: str = "",
                    meal_type: str = "") -> str:
    """Find food feedback by menu ID, date or meal type.

    At least one filter is required.
    """
    menu_id = menu_id.strip()
    menu_date = menu_date.strip()
    meal_type = meal_type.strip().lower()

    if not menu_id and not menu_date and not meal_type:
        return "[]"

    menus = _read_csv("daily_menus.csv")
    feedback = _read_csv("food_feedback.csv")

    matching_menu_ids = {
        menu["id"]
        for menu in menus
        if (not menu_id or menu["id"] == menu_id)
        and (not menu_date or menu["menu_date"] == menu_date)
        and (not meal_type or menu["meal_type"].lower() == meal_type)
    }

    residents = {
        resident["id"]: resident
        for resident in _read_csv("residents.csv")
    }

    results = []

    for record in feedback:
        if record["daily_menu_id"] not in matching_menu_ids:
            continue

        results.append({
            **record,
            "resident": residents.get(record["resident_id"], {})
        })

    return _json(results)
