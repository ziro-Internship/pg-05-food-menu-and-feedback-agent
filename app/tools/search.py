
"""Read-only food search tool for the PG Food Menu Agent."""

import csv
import json
from pathlib import Path

from langchain_core.tools import tool

DATA_DIR = Path(__file__).resolve().parents[2] / "data"


def _read_food_items() -> list[dict]:
    """Load food items from the existing CSV file."""
    file_path = DATA_DIR / "food_items.csv"

    if not file_path.exists():
        return []

    with file_path.open("r", encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


@tool
def search_food(query: str) -> str:
    """Search food items by food name, category or vegetarian status.

    Examples: dosa, rice, breakfast, dinner, vegetarian, non-vegetarian.
    Returns at most 10 matching food items as JSON.
    """
    query = query.strip().lower()

    if not query:
        return "[]"

    foods = _read_food_items()

    if query in ("vegetarian", "veg"):
        results = [
            food for food in foods
            if food.get("is_vegetarian", "").strip().lower() == "true"
        ]

    elif query in ("non-vegetarian", "non vegetarian", "nonveg", "non-veg"):
        results = [
            food for food in foods
            if food.get("is_vegetarian", "").strip().lower() == "false"
        ]

    else:
        results = [
            food for food in foods
            if query in food.get("food_name", "").lower()
            or query in food.get("category", "").lower()
        ]

    return json.dumps(results[:10], ensure_ascii=False)
