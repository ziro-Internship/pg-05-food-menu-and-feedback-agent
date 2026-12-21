
import csv
import json
from pathlib import Path

from app.tools.search import search_food

DATA_FILE = Path(__file__).resolve().parents[1] / "data" / "food_items.csv"


def read_food_items():
    with open(DATA_FILE, encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def test_search_food_by_name():
    foods = read_food_items()
    assert foods

    food_name = foods[0]["food_name"]

    result = json.loads(
        search_food.invoke({"query": food_name})
    )

    assert result
    assert any(
        food_name.lower() in item["food_name"].lower()
        for item in result
    )


def test_search_food_by_category():
    foods = read_food_items()
    category = foods[0]["category"]

    result = json.loads(
        search_food.invoke({"query": category})
    )

    assert result
    assert all(
        category.lower() in item["category"].lower()
        for item in result
    )


def test_search_food_empty_query():
    assert search_food.invoke({"query": "  "}) == "[]"


def test_search_food_no_matching_result():
    result = json.loads(
        search_food.invoke({"query": "xyz_no_matching_food_123"})
    )

    assert result == []
