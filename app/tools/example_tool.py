
import csv
import json
from datetime import date, datetime
from pathlib import Path

from langchain_core.tools import tool


# Project data folder
DATA_DIR = Path(__file__).resolve().parents[2] / "data"

MENUS_FILE = DATA_DIR / "daily_menus.csv"
MENU_ITEMS_FILE = DATA_DIR / "daily_menu_items.csv"
FOOD_ITEMS_FILE = DATA_DIR / "food_items.csv"
FEEDBACK_FILE = DATA_DIR / "food_feedback.csv"
RESIDENTS_FILE = DATA_DIR / "residents.csv"


def _read_csv(file_path: Path) -> list[dict]:
    """Read records from a CSV file."""
    if not file_path.exists():
        raise FileNotFoundError(
            f"Data file not found: {file_path}"
        )

    with file_path.open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        return list(csv.DictReader(file))


def _valid_date(value: str) -> bool:
    """Validate YYYY-MM-DD date format."""
    try:
        datetime.strptime(value, "%Y-%m-%d")
        return True
    except (ValueError, TypeError):
        return False


@tool
def get_menu(menu_date: str, meal_type: str = "") -> str:
    """Get the food menu for a date. Optionally filter by Breakfast, Lunch or Dinner."""

    if not _valid_date(menu_date):
        return "Invalid date. Please use YYYY-MM-DD format."

    menus = _read_csv(MENUS_FILE)
    menu_items = _read_csv(MENU_ITEMS_FILE)
    food_items = _read_csv(FOOD_ITEMS_FILE)

    matching_menus = [
        menu for menu in menus
        if menu.get("menu_date", "").strip() == menu_date.strip()
        and (
            not meal_type
            or menu.get("meal_type", "").strip().lower()
            == meal_type.strip().lower()
        )
    ]

    if not matching_menus:
        return f"No menu found for {menu_date}."

    food_lookup = {
        item["id"].strip(): item
        for item in food_items
    }

    results = []

    for menu in matching_menus:
        items = []

        for item in menu_items:
            if (
                item.get("daily_menu_id", "").strip()
                == menu.get("id", "").strip()
            ):
                food = food_lookup.get(
                    item.get("food_item_id", "").strip()
                )

                if food:
                    items.append({
                        "food_name": food.get("food_name", ""),
                        "is_vegetarian": food.get("is_vegetarian", "")
                    })

        results.append({
            "menu_id": menu["id"],
            "date": menu["menu_date"],
            "meal_type": menu["meal_type"],
            "food_items": items
        })

    return json.dumps(
        results, indent=2, ensure_ascii=False
    )


@tool
def submit_feedback(
    resident_id: str,
    daily_menu_id: str,
    rating: int,
    comment: str
) -> str:
    """Save resident food feedback. Requires human approval."""

    if not isinstance(rating, int) or not 1 <= rating <= 5:
        return "Invalid rating. Rating must be an integer between 1 and 5."

    if not comment or not comment.strip():
        return "Feedback comment cannot be empty."

    residents = _read_csv(RESIDENTS_FILE)
    menus = _read_csv(MENUS_FILE)
    feedback = _read_csv(FEEDBACK_FILE)

    resident = next(
        (
            r for r in residents
            if r.get("id", "").strip() == resident_id.strip()
        ),
        None
    )

    if (
        not resident
        or resident.get("status", "").strip().lower() != "active"
    ):
        return "Resident not found or inactive. Feedback not saved."

    if not any(
        m.get("id", "").strip() == daily_menu_id.strip()
        for m in menus
    ):
        return "Invalid menu ID. Feedback not saved."

    # Generate the next feedback ID.
    existing_numbers = [
        int(row["id"][2:])
        for row in feedback
        if row.get("id", "").startswith("FB")
        and row["id"][2:].isdigit()
    ]

    next_number = max(existing_numbers, default=0) + 1
    feedback_id = f"FB{next_number:04d}"

    feedback_record = {
        "id": feedback_id,
        "resident_id": resident_id.strip(),
        "daily_menu_id": daily_menu_id.strip(),
        "rating": rating,
        "comment": comment.strip(),
        "feedback_date": date.today().isoformat()
    }

    # Append feedback without deleting existing records.
    with FEEDBACK_FILE.open(
        "a", encoding="utf-8", newline=""
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "id",
                "resident_id",
                "daily_menu_id",
                "rating",
                "comment",
                "feedback_date"
            ]
        )
        writer.writerow(feedback_record)

    return json.dumps({
        "message": "Feedback submitted successfully.",
        "feedback_id": feedback_id,
        "resident_id": resident_id.strip(),
        "rating": rating
    })


@tool
def get_feedback_summary(
    start_date: str = "",
    end_date: str = "",
    meal_type: str = ""
) -> str:
    """Get average ratings and resident feedback comments."""

    for value in (start_date, end_date):
        if value and not _valid_date(value):
            return "Invalid date. Use YYYY-MM-DD format."

    if start_date and end_date and start_date > end_date:
        return "Start date cannot be later than end date."

    feedback = _read_csv(FEEDBACK_FILE)
    menus = _read_csv(MENUS_FILE)

    menu_lookup = {
        menu["id"].strip(): menu
        for menu in menus
    }

    filtered = []

    for record in feedback:
        menu = menu_lookup.get(
            record.get("daily_menu_id", "").strip()
        )

        if not menu:
            continue

        feedback_date = record.get("feedback_date", "").strip()

        if start_date and feedback_date < start_date:
            continue

        if end_date and feedback_date > end_date:
            continue

        if (
            meal_type
            and menu.get("meal_type", "").strip().lower()
            != meal_type.strip().lower()
        ):
            continue

        filtered.append(record)

    if not filtered:
        return "No feedback records found."

    ratings = [
        int(record["rating"]) for record in filtered
    ]

    summary = {
        "total_feedback": len(filtered),
        "average_rating": round(
            sum(ratings) / len(ratings), 2
        ),
        "rating_distribution": {
            str(rating): ratings.count(rating)
            for rating in range(1, 6)
        },
        "comments": [
            record["comment"] for record in filtered
        ],
        "filters": {
            "start_date": start_date or "All dates",
            "end_date": end_date or "All dates",
            "meal_type": meal_type or "All meals"
        }
    }

    return json.dumps(
        summary, indent=2, ensure_ascii=False
    )
