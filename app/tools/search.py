
"""Read-only food search tool for the PG Food Menu Agent."""

import csv
import json
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parents[2] / "data"


def _read_food_items() -> list[dict]:
    """Load food items from the existing CSV file."""
    file_path = DATA_DIR / "food_items.csv"

    if not file_path.exists():
        return []

    with file_path.open("r", encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


from langchain_core.tools import tool


@tool
def search_food(query: str) -> str:
    """Search food items by food name or category.

    Example: search for dosa, rice, breakfast or dinner.
    Returns at most 10 matching food items as JSON.
    """
    query = query.strip().lower()

    if not query:
        return "[]"

    foods = _read_food_items()

    results = [
        food for food in foods
        if query in food.get("food_name", "").lower()
        or query in food.get("category", "").lower()
    ]

    return json.dumps(results[:10], ensure_ascii=False)
