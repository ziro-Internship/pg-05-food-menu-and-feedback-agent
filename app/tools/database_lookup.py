"""Database lookup tools for PG food menus and tenant feedback."""

import csv
import json
import re
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from itertools import combinations
from pathlib import Path

from langchain_core.tools import tool

DATA_DIR = Path(__file__).resolve().parents[2] / "data"


# --------------------------------------------------
# SENTIMENT COMMENTS
# --------------------------------------------------

POSITIVE_COMMENTS = {
    "lunch was tasty and healthy",
    "the food was delicious",
    "the food was properly cooked",
    "food quality was good",
    "good taste",
    "very tasty",
    "excellent food",
    "food was nice",
    "i liked the food",
}

NEGATIVE_COMMENTS = {
    "dinner needs improvement",
    "food was not good",
    "food was cold",
    "food was too oily",
    "too much oil",
    "food was spicy",
    "poor food quality",
    "taste was bad",
    "food was not tasty",
}

NEUTRAL_COMMENTS = {
    "average food",
    "food was okay",
    "normal food",
    "average taste",
}


# --------------------------------------------------
# COMMON HELPERS
# --------------------------------------------------

def _read_csv(filename):
    """Read a CSV file from the project's data directory."""

    file_path = DATA_DIR / filename

    if not file_path.exists():
        return []

    with open(
        file_path,
        "r",
        encoding="utf-8-sig",
        newline="",
    ) as file:
        return list(csv.DictReader(file))


def _json(data):
    """Convert Python data into JSON text."""

    return json.dumps(
        data,
        indent=2,
        ensure_ascii=False,
    )


def _valid_date(value):
    """Validate and parse a date strictly in YYYY-MM-DD format."""

    if not isinstance(value, str):
        return None

    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return None

    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        return None


def _valid_analysis_mode(mode):
    """Validate feedback analysis mode."""

    allowed_modes = {"historical", "all"}

    if mode not in allowed_modes:
        return None

    return mode


def _is_historical_feedback(feedback, today=None):
    """Return True when feedback is dated today or earlier."""

    if today is None:
        today = date.today()

    feedback_date = _valid_date(
        feedback.get("feedback_date", "")
    )

    return (
        feedback_date is not None
        and feedback_date <= today
    )


def _extract_comment(feedback):
    """Extract the feedback comment."""

    return feedback.get("comment", "").strip()


def _normalize_comment(comment):
    """Normalize feedback text for sentiment matching."""

    comment = comment.lower().strip()
    comment = re.sub(r"[^\w\s]", "", comment)
    comment = re.sub(r"\s+", " ", comment)

    return comment


def _get_food_name(food):
    """Return the correct food name from food_items.csv."""

    return food.get("food_name", "").strip()


def _get_historical_rating(feedback):
    """Return a valid rating between 1 and 5, or None."""

    try:
        rating = float(feedback.get("rating", ""))
    except (ValueError, TypeError):
        return None

    if not 1 <= rating <= 5:
        return None

    return rating


def _get_historical_menu_lookup(menus, today):
    """Return menus having valid dates that are not in the future."""

    return {
        menu.get("id"): menu
        for menu in menus
        if menu.get("id")
        and _valid_date(menu.get("menu_date", "")) is not None
        and _valid_date(menu.get("menu_date", "")) <= today
    }


def _get_menu_item_lookup(menu_items):
    """
    Group menu items by daily menu ID.

    Supports both:
    - Actual CSV column: food_item_id
    - Legacy/test column: food_id
    """

    lookup = defaultdict(list)

    for item in menu_items:

        menu_id = item.get("daily_menu_id")

        food_id = (
            item.get("food_item_id")
            or item.get("food_id")
        )

        if menu_id:

            normalized_item = dict(item)
            normalized_item["food_id"] = food_id

            lookup[menu_id].append(normalized_item)

    return lookup


# --------------------------------------------------
# MENU LOOKUP
# --------------------------------------------------

@tool
def lookup_menu(
    menu_date: str = "",
    meal_type: str = "",
    date_value: str = "",
):
    """
    Look up daily food menus using an optional date
    and meal type.

    Supports menu_date and date_value for compatibility.
    """

    if not menu_date:
        menu_date = date_value

    if not menu_date and not meal_type:
        return "[]"

    if menu_date and _valid_date(menu_date) is None:
        return "[]"

    menus = _read_csv("daily_menus.csv")
    menu_items = _read_csv("daily_menu_items.csv")
    foods = _read_csv("food_items.csv")

    food_lookup = {
        food.get("id", ""): food
        for food in foods
    }

    menu_item_lookup = _get_menu_item_lookup(menu_items)

    results = []

    for menu in menus:

        if (
            menu_date
            and menu.get("menu_date") != menu_date
        ):
            continue

        if (
            meal_type
            and menu.get("meal_type", "").strip().lower()
            != meal_type.strip().lower()
        ):
            continue

        food_items = []

        for menu_item in menu_item_lookup.get(
            menu.get("id"), []
        ):

            food = food_lookup.get(
                menu_item.get("food_id")
            )

            if food:
                food_items.append({
                    "food_id": food.get("id"),
                    "food_name": _get_food_name(food),
                    "category": food.get("category"),
                    "is_vegetarian": food.get("is_vegetarian"),
                })

        results.append({
            "menu_id": menu.get("id"),
            "menu_date": menu.get("menu_date"),
            "meal_type": menu.get("meal_type"),
            "food_items": food_items,
        })

    return _json(results)


# --------------------------------------------------
# FEEDBACK LOOKUP
# --------------------------------------------------

@tool
def lookup_feedback(
    resident_id: str = "",
    date_value: str = "",
    limit: int = 20,
    menu_id: str = "",
):
    """Look up tenant food feedback using resident ID,
    feedback date, or daily menu ID."""

    if not resident_id and not date_value and not menu_id:
        return "[]"

    if date_value and _valid_date(date_value) is None:
        return "[]"

    feedback_records = _read_csv("food_feedback.csv")

    results = []

    for feedback in feedback_records:

        if (
            resident_id
            and feedback.get("resident_id") != resident_id
        ):
            continue

        if (
            date_value
            and feedback.get("feedback_date") != date_value
        ):
            continue

        if (
            menu_id
            and feedback.get("daily_menu_id") != menu_id
        ):
            continue

        results.append(feedback)

    try:
        limit = max(0, int(limit))
    except (ValueError, TypeError):
        limit = 20

    results = results[:limit]

    return _json(results)


# --------------------------------------------------
# FEEDBACK ANALYSIS
# --------------------------------------------------

@tool
def analyze_feedback(
    analysis_mode: str = "historical",
):
    """Analyze tenant feedback and calculate ratings and sentiment."""

    mode = _valid_analysis_mode(analysis_mode)

    if mode is None:
        return _json({
            "error": (
                "Invalid analysis mode. "
                "Use historical or all."
            )
        })

    feedback_records = _read_csv("food_feedback.csv")

    if mode == "historical":
        feedback_records = [
            feedback
            for feedback in feedback_records
            if _is_historical_feedback(feedback)
        ]

    ratings = []

    for feedback in feedback_records:

        rating = _get_historical_rating(feedback)

        if rating is not None:
            ratings.append(rating)

    total_feedback = len(feedback_records)

    average_rating = (
        round(sum(ratings) / len(ratings), 2)
        if ratings
        else 0
    )

    sentiment_counts = Counter()

    for feedback in feedback_records:

        comment = _normalize_comment(
            _extract_comment(feedback)
        )

        if comment in POSITIVE_COMMENTS:
            sentiment_counts["positive"] += 1

        elif comment in NEGATIVE_COMMENTS:
            sentiment_counts["negative"] += 1

        elif comment in NEUTRAL_COMMENTS:
            sentiment_counts["neutral"] += 1

        else:
            sentiment_counts["unclassified"] += 1

    return _json({
        "analysis_mode": mode,
        "total_feedback_analyzed": total_feedback,
        "average_rating": average_rating,
        "sentiment_analysis": dict(sentiment_counts),
    })


# --------------------------------------------------
# SUBMIT FEEDBACK
# --------------------------------------------------

@tool
def submit_feedback(
    resident_id: str,
    rating: int,
    comment: str,
    daily_menu_id: str = "",
    menu_date: str = "",
    meal_type: str = "",
):
    """
    Submit feedback after user approval.

    Validates resident, rating, comment and menu.
    Prevents duplicate feedback for the same resident and menu.
    Saves feedback safely to food_feedback.csv.
    """

    resident_id = str(resident_id or "").strip()
    daily_menu_id = str(daily_menu_id or "").strip()
    menu_date = str(menu_date or "").strip()
    meal_type = str(meal_type or "").strip()
    comment = str(comment or "").strip()

    # 1. Validate required fields.
    if not resident_id:
        return _json({
            "status": "error",
            "message": "Resident ID is required."
        })

    if not comment:
        return _json({
            "status": "error",
            "message": "Feedback comment is required."
        })

    # 2. Validate rating.
    try:
        if isinstance(rating, bool):
            raise ValueError

        numeric_rating = float(rating)

        if not numeric_rating.is_integer():
            raise ValueError

        rating = int(numeric_rating)

    except (ValueError, TypeError):
        return _json({
            "status": "error",
            "message": "Rating must be a whole number between 1 and 5."
        })

    if rating < 1 or rating > 5:
        return _json({
            "status": "error",
            "message": "Rating must be between 1 and 5."
        })

    # 3. Validate menu date.
    if menu_date and _valid_date(menu_date) is None:
        return _json({
            "status": "error",
            "message": "Invalid menu date. Use YYYY-MM-DD format."
        })

    # 4. Load resident and menu records.
    residents = _read_csv("residents.csv")
    menus = _read_csv("daily_menus.csv")

    # 5. Validate resident.
    resident = next(
        (
            r for r in residents
            if r.get("id", "").strip() == resident_id
        ),
        None
    )

    if resident is None:
        return _json({
            "status": "error",
            "message": "Resident ID not found."
        })

    resident_status = resident.get(
        "status", ""
    ).strip().lower()

    if resident_status != "active":
        return _json({
            "status": "error",
            "message": "Inactive residents cannot submit feedback."
        })

    # 6. Resolve menu ID if it was not supplied.
    if not daily_menu_id:

        if not menu_date or not meal_type:
            return _json({
                "status": "error",
                "message": (
                    "Provide daily_menu_id or both "
                    "menu_date and meal_type."
                )
            })

        matching_menus = [
            menu for menu in menus
            if menu.get("menu_date", "").strip() == menu_date
            and menu.get("meal_type", "").strip().lower()
            == meal_type.lower()
        ]

        if not matching_menus:
            return _json({
                "status": "error",
                "message": (
                    f"No {meal_type} menu found for {menu_date}."
                )
            })

        if len(matching_menus) > 1:
            return _json({
                "status": "error",
                "message": (
                    "Multiple matching menus found. "
                    "Please provide the daily_menu_id."
                )
            })

        daily_menu_id = matching_menus[0].get(
            "id", ""
        ).strip()

    # 7. Validate selected menu.
    selected_menu = next(
        (
            menu for menu in menus
            if menu.get("id", "").strip() == daily_menu_id
        ),
        None
    )

    if selected_menu is None:
        return _json({
            "status": "error",
            "message": "Daily menu ID not found."
        })

    # 8. Verify date and meal type.
    selected_date = selected_menu.get(
        "menu_date", ""
    ).strip()

    selected_meal = selected_menu.get(
        "meal_type", ""
    ).strip()

    if menu_date and selected_date != menu_date:
        return _json({
            "status": "error",
            "message": "Menu date does not match the daily menu ID."
        })

    if meal_type and selected_meal.lower() != meal_type.lower():
        return _json({
            "status": "error",
            "message": "Meal type does not match the daily menu ID."
        })

    # 9. Load existing feedback.
    file_path = DATA_DIR / "food_feedback.csv"

    feedback_records = _read_csv("food_feedback.csv")

    # 10. Prevent duplicate feedback.
    duplicate_feedback = any(
        feedback.get("resident_id", "").strip() == resident_id
        and feedback.get("daily_menu_id", "").strip() == daily_menu_id
        for feedback in feedback_records
    )

    if duplicate_feedback:
        return _json({
            "status": "error",
            "message": (
                "You have already submitted feedback "
                "for this meal."
            )
        })

    # 11. Generate the next unique feedback ID.
    numeric_ids = []

    for feedback in feedback_records:

        feedback_id = feedback.get("id", "").strip()

        match = re.fullmatch(
            r"FB(\d+)",
            feedback_id,
            re.IGNORECASE
        )

        if match:
            numeric_ids.append(int(match.group(1)))

    next_id = max(numeric_ids, default=0) + 1

    feedback_id = f"FB{next_id:04d}"

    # 12. Create feedback record.
    new_feedback = {
        "id": feedback_id,
        "resident_id": resident_id,
        "daily_menu_id": daily_menu_id,
        "rating": rating,
        "comment": comment,
        "feedback_date": date.today().isoformat(),
    }

    # 13. Define CSV columns.
    fieldnames = [
        "id",
        "resident_id",
        "daily_menu_id",
        "rating",
        "comment",
        "feedback_date",
    ]

    # 14. Save feedback.
    try:
        file_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        file_exists = (
            file_path.exists()
            and file_path.stat().st_size > 0
        )

        with open(
            file_path,
            "a",
            encoding="utf-8",
            newline=""
        ) as file:

            writer = csv.DictWriter(
                file,
                fieldnames=fieldnames
            )

            if not file_exists:
                writer.writeheader()

            writer.writerow(new_feedback)

    except OSError as error:
        return _json({
            "status": "error",
            "message": f"Unable to save feedback: {error}"
        })

    # 15. Return success response.
    return _json({
        "status": "success",
        "message": "Feedback submitted successfully.",
        "feedback": new_feedback,
    })


# --------------------------------------------------
# TOP PREFERRED FOODS
# --------------------------------------------------

@tool
def get_top_preferred_foods(limit: int = 5):
    """Find foods associated with the highest-rated historical meals."""

    feedback_records = _read_csv("food_feedback.csv")
    menus = _read_csv("daily_menus.csv")
    menu_items = _read_csv("daily_menu_items.csv")
    foods = _read_csv("food_items.csv")

    today = date.today()

    menu_lookup = _get_historical_menu_lookup(
        menus, today
    )

    menu_item_lookup = _get_menu_item_lookup(
        menu_items
    )

    food_lookup = {
        food.get("id"): food
        for food in foods
    }

    food_ratings = defaultdict(list)

    for feedback in feedback_records:

        if not _is_historical_feedback(feedback, today):
            continue

        menu_id = feedback.get("daily_menu_id")
        menu = menu_lookup.get(menu_id)

        if not menu:
            continue

        rating = _get_historical_rating(feedback)

        if rating is None:
            continue

        for item in menu_item_lookup.get(menu_id, []):

            food_id = item.get("food_id")

            if food_id in food_lookup:
                food_ratings[food_id].append(rating)

    results = []

    for food_id, ratings in food_ratings.items():

        food = food_lookup[food_id]

        results.append({
            "food_id": food_id,
            "food_name": _get_food_name(food),
            "historical_meal_average": round(
                sum(ratings) / len(ratings), 2
            ),
            "historical_rating_count": len(ratings),
        })

    results.sort(
        key=lambda item: (
            item["historical_meal_average"],
            item["historical_rating_count"],
        ),
        reverse=True,
    )

    try:
        limit = max(0, int(limit))
    except (ValueError, TypeError):
        limit = 5

    return _json({
        "total_foods": len(results),
        "top_preferred_foods": results[:limit],
        "note": (
            "These are meal-level ratings associated with foods served "
            "in those meals. They are not individual food ratings."
        ),
    })


# --------------------------------------------------
# LOWEST RATED MEALS
# --------------------------------------------------

@tool
def get_lowest_rated_meals(limit: int = 5):
    """Find historical meals with the lowest average feedback ratings."""

    feedback_records = _read_csv("food_feedback.csv")
    menus = _read_csv("daily_menus.csv")
    menu_items = _read_csv("daily_menu_items.csv")
    foods = _read_csv("food_items.csv")

    today = date.today()

    menu_lookup = _get_historical_menu_lookup(
        menus, today
    )

    menu_item_lookup = _get_menu_item_lookup(
        menu_items
    )

    food_lookup = {
        food.get("id"): food
        for food in foods
    }

    menu_ratings = defaultdict(list)

    for feedback in feedback_records:

        if not _is_historical_feedback(feedback, today):
            continue

        menu_id = feedback.get("daily_menu_id")

        if menu_id not in menu_lookup:
            continue

        rating = _get_historical_rating(feedback)

        if rating is not None:
            menu_ratings[menu_id].append(rating)

    results = []

    for menu_id, ratings in menu_ratings.items():

        menu = menu_lookup[menu_id]

        food_names = [
            _get_food_name(food_lookup[item.get("food_id")])
            for item in menu_item_lookup.get(menu_id, [])
            if item.get("food_id") in food_lookup
        ]

        results.append({
            "menu_id": menu_id,
            "date": menu.get("menu_date"),
            "meal_type": menu.get("meal_type"),
            "foods": food_names,
            "average_rating": round(
                sum(ratings) / len(ratings), 2
            ),
            "rating_count": len(ratings),
        })

    results.sort(
        key=lambda item: item["average_rating"]
    )

    try:
        limit = max(0, int(limit))
    except (ValueError, TypeError):
        limit = 5

    return _json({
        "lowest_rated_meals": results[:limit],
        "note": "Only historical meal feedback is included.",
    })


# --------------------------------------------------
# MENU IMPROVEMENT RECOMMENDATIONS
# --------------------------------------------------

@tool
def generate_menu_recommendations():
    """Generate menu improvement recommendations from historical feedback."""

    feedback_records = _read_csv("food_feedback.csv")
    menus = _read_csv("daily_menus.csv")

    today = date.today()

    menu_lookup = _get_historical_menu_lookup(
        menus, today
    )

    historical_feedback = [
        feedback
        for feedback in feedback_records
        if _is_historical_feedback(feedback, today)
        and feedback.get("daily_menu_id") in menu_lookup
    ]

    ratings = []

    for feedback in historical_feedback:

        rating = _get_historical_rating(feedback)

        if rating is not None:
            ratings.append(rating)

    average_rating = (
        round(sum(ratings) / len(ratings), 2)
        if ratings
        else 0
    )

    recommendations = []

    recommendation_rules = [
        (
            ["oil", "oily"],
            "Food preparation",
            "Consider reducing the amount of oil used in food preparation.",
        ),
        (
            ["spicy", "spice"],
            "Spice level",
            "Review spice levels and consider offering balanced spice options.",
        ),
        (
            ["cold"],
            "Food temperature",
            "Improve food serving temperature and maintain proper food warmth.",
        ),
        (
            ["taste", "tasty", "delicious"],
            "Taste and quality",
            "Review taste consistency and collect more detailed dish-level feedback.",
        ),
        (
            ["quality", "cooked"],
            "Food quality",
            "Review ingredient quality and cooking consistency.",
        ),
    ]

    all_comments = " ".join(
        _extract_comment(feedback).lower()
        for feedback in historical_feedback
    )

    for keywords, category, recommendation in recommendation_rules:

        if any(
            keyword in all_comments
            for keyword in keywords
        ):
            recommendations.append({
                "category": category,
                "recommendation": recommendation,
            })

    if average_rating < 3:
        recommendations.append({
            "category": "Overall satisfaction",
            "recommendation": (
                "Review low-rated meals and gather more specific "
                "feedback from tenants."
            ),
        })

    if not recommendations:
        recommendations.append({
            "category": "General improvement",
            "recommendation": (
                "Continue monitoring tenant feedback and maintain "
                "food quality."
            ),
        })

    return _json({
        "analysis_mode": "historical",
        "total_feedback_analyzed": len(historical_feedback),
        "average_rating": average_rating,
        "menu_improvement_recommendations": recommendations,
        "note": (
            "Recommendations are based on historical feedback comments "
            "and ratings."
        ),
    })


# --------------------------------------------------
# WEEKLY MENU GENERATION
# --------------------------------------------------

@tool
def generate_weekly_menu(start_date: str = ""):
    """
    Generate a seven-day weekly menu proposal using historical feedback.

    The function is read-only. It does not modify any CSV files.
    It avoids repeating the same meal combinations within each meal type
    whenever enough unique combinations are available.
    """

    today = date.today()

    if start_date:

        parsed_start_date = _valid_date(start_date)

        if parsed_start_date is None:
            return _json({
                "status": "error",
                "message": (
                    "Invalid start date. Use YYYY-MM-DD format."
                ),
            })

        plan_start = parsed_start_date

    else:

        days_until_monday = (7 - today.weekday()) % 7

        if days_until_monday == 0:
            days_until_monday = 7

        plan_start = today + timedelta(
            days=days_until_monday
        )

    plan_end = plan_start + timedelta(days=6)

    foods = _read_csv("food_items.csv")
    menus = _read_csv("daily_menus.csv")
    menu_items = _read_csv("daily_menu_items.csv")
    feedback_records = _read_csv("food_feedback.csv")

    if not foods:
        return _json({
            "status": "error",
            "message": "No food items found in food_items.csv.",
        })

    food_by_id = {
        food.get("id"): food
        for food in foods
        if food.get("id")
    }

    menu_by_id = {
        menu.get("id"): menu
        for menu in menus
        if menu.get("id")
    }

    menu_item_lookup = _get_menu_item_lookup(
        menu_items
    )

    foods_by_category = defaultdict(list)

    for food in foods:

        category = food.get(
            "category", ""
        ).strip().lower()

        if category:
            foods_by_category[category].append(food)

    # Associate foods with historical meal ratings.

    historical_ratings = defaultdict(list)

    historical_feedback_count = 0

    for feedback in feedback_records:

        if not _is_historical_feedback(feedback, today):
            continue

        menu_id = feedback.get("daily_menu_id")

        menu = menu_by_id.get(menu_id)

        if not menu:
            continue

        menu_date = _valid_date(
            menu.get("menu_date", "")
        )

        if menu_date is None or menu_date > today:
            continue

        rating = _get_historical_rating(feedback)

        if rating is None:
            continue

        associated_food_ids = {
            item.get("food_id")
            for item in menu_item_lookup.get(menu_id, [])
            if item.get("food_id") in food_by_id
        }

        if not associated_food_ids:
            continue

        historical_feedback_count += 1

        for food_id in associated_food_ids:
            historical_ratings[food_id].append(rating)

    def food_score(food):

        food_id = food.get("id")

        ratings = historical_ratings.get(
            food_id, []
        )

        if not ratings:
            return 3.0

        return sum(ratings) / len(ratings)

    used_combinations = defaultdict(set)
    previous_day_foods = defaultdict(set)

    food_usage_count = Counter()

    consecutive_repeat_count = 0
    repeated_combination_count = 0

    menu = []

    meal_categories = [
        "breakfast",
        "lunch",
        "dinner",
    ]

    for day_number in range(7):

        current_date = plan_start + timedelta(
            days=day_number
        )

        for meal_category in meal_categories:

            available_foods = foods_by_category.get(
                meal_category, []
            )

            if not available_foods:

                menu.append({
                    "date": current_date.isoformat(),
                    "meal_type": meal_category.title(),
                    "items": [],
                    "warning": (
                        "No food items available for this meal category."
                    ),
                })

                continue

            ranked_foods = sorted(
                available_foods,
                key=lambda food: (
                    food_score(food),
                    -food_usage_count[food.get("id")],
                    _get_food_name(food).lower(),
                ),
                reverse=True,
            )

            item_count = min(
                2, len(ranked_foods)
            )

            selected_foods = []

            if item_count == 1:

                selected_foods = [
                    ranked_foods[0]
                ]

            else:

                best_pair = None
                best_pair_score = float("-inf")

                for food_a, food_b in combinations(
                    ranked_foods, 2
                ):

                    food_id_a = food_a.get("id")
                    food_id_b = food_b.get("id")

                    pair_key = tuple(
                        sorted([
                            food_id_a,
                            food_id_b,
                        ])
                    )

                    if pair_key in used_combinations[meal_category]:
                        continue

                    consecutive_repeats = (
                        int(
                            food_id_a
                            in previous_day_foods[meal_category]
                        )
                        + int(
                            food_id_b
                            in previous_day_foods[meal_category]
                        )
                    )

                    pair_score = (
                        food_score(food_a)
                        + food_score(food_b)
                        - (consecutive_repeats * 10)
                        - (
                            food_usage_count[food_id_a]
                            + food_usage_count[food_id_b]
                        ) * 0.5
                    )

                    if pair_score > best_pair_score:

                        best_pair_score = pair_score
                        best_pair = (food_a, food_b)

                if best_pair is None:

                    repeated_combination_count += 1

                    best_pair = max(
                        combinations(ranked_foods, 2),
                        key=lambda pair: (
                            food_score(pair[0])
                            + food_score(pair[1])
                            - (
                                int(
                                    pair[0].get("id")
                                    in previous_day_foods[meal_category]
                                )
                                + int(
                                    pair[1].get("id")
                                    in previous_day_foods[meal_category]
                                )
                            ) * 10
                            - (
                                food_usage_count[
                                    pair[0].get("id")
                                ]
                                + food_usage_count[
                                    pair[1].get("id")
                                ]
                            ) * 0.5
                        ),
                    )

                selected_foods = list(best_pair)

            selected_items = []

            current_food_ids = set()

            for food in selected_foods:

                food_id = food.get("id")

                ratings = historical_ratings.get(
                    food_id, []
                )

                vegetarian_value = food.get(
                    "is_vegetarian", ""
                ).strip().lower()

                is_vegetarian = vegetarian_value in {
                    "true",
                    "1",
                    "yes",
                    "y",
                }

                selected_items.append({
                    "food_id": food_id,
                    "food_name": _get_food_name(food),
                    "is_vegetarian": is_vegetarian,
                    "historical_meal_average": round(
                        food_score(food), 2
                    ),
                    "historical_rating_count": len(
                        ratings
                    ),
                })

                current_food_ids.add(food_id)

                food_usage_count[food_id] += 1

            repeated_foods = (
                current_food_ids
                & previous_day_foods[meal_category]
            )

            if repeated_foods:
                consecutive_repeat_count += len(
                    repeated_foods
                )

            if len(selected_items) == 2:

                combination_key = tuple(
                    sorted(current_food_ids)
                )

                used_combinations[meal_category].add(
                    combination_key
                )

            previous_day_foods[meal_category] = (
                current_food_ids
            )

            menu.append({
                "date": current_date.isoformat(),
                "meal_type": meal_category.title(),
                "items": selected_items,
            })

    planning_notes = [
        "Only food items from food_items.csv were used.",
        "Two food items are selected per meal where available.",
        "Historical meal ratings are used as preference signals.",
        "Feedback and menu records dated in the future are excluded.",
        "Food rotation helps reduce repeated dishes.",
        "Unique meal combinations are preferred within each meal category.",
        "Consecutive-day food repetition is penalized.",
        "Ratings represent whole-meal feedback, not individual food ratings.",
        "Foods without historical ratings receive a neutral default score of 3.0.",
        "This is a proposal. No CSV records were changed.",
    ]

    if consecutive_repeat_count:

        planning_notes.append(
            f"{consecutive_repeat_count} consecutive food repetitions "
            "could not be fully avoided."
        )

    if repeated_combination_count:

        planning_notes.append(
            f"{repeated_combination_count} meal combinations had to be "
            "reused because unique combinations were exhausted."
        )

    return _json({
        "status": "proposal_only",
        "start_date": plan_start.isoformat(),
        "end_date": plan_end.isoformat(),
        "total_days": 7,
        "total_meal_slots": len(menu),
        "feedback_records_used": historical_feedback_count,
        "menu": menu,
        "planning_notes": planning_notes,
    })