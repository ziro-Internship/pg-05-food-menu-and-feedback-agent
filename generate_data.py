
import pandas as pd
import random
from faker import Faker
from pathlib import Path
from datetime import date, timedelta

# Initialize Faker
fake = Faker("en_IN")
Faker.seed(42)
random.seed(42)

# Create Data folder
DATA_DIR = Path("Data")
DATA_DIR.mkdir(exist_ok=True)

print("Starting synthetic data generation...")


# ==========================================
# 1. RESIDENTS TABLE
# ==========================================

residents = []

for i in range(1, 51):
    residents.append({
        "id": f"R{i:04d}",
        "name": fake.name(),
        "room_number": f"{random.choice(['A', 'B', 'C'])}{100 + i}",
        "city": random.choice([
            "Hyderabad",
            "Secunderabad",
            "Warangal",
            "Vijayawada",
            "Guntur"
        ]),
        "status": random.choice([
            "active", "active", "active", "inactive"
        ])
    })


# ==========================================
# 2. FOOD ITEMS TABLE
# ==========================================

food_list = [
    ("Idli", "Breakfast", True),
    ("Dosa", "Breakfast", True),
    ("Puri", "Breakfast", True),
    ("Upma", "Breakfast", True),
    ("Poha", "Breakfast", True),
    ("Pongal", "Breakfast", True),
    ("Vada", "Breakfast", True),
    ("Paratha", "Breakfast", True),

    ("Veg Meals", "Lunch", True),
    ("Chicken Biryani", "Lunch", False),
    ("Veg Biryani", "Lunch", True),
    ("Dal Rice", "Lunch", True),
    ("Curd Rice", "Lunch", True),
    ("Sambar Rice", "Lunch", True),
    ("Fish Curry Rice", "Lunch", False),
    ("Paneer Rice", "Lunch", True),

    ("Chapati", "Dinner", True),
    ("Paneer Curry", "Dinner", True),
    ("Chicken Curry", "Dinner", False),
    ("Veg Pulao", "Dinner", True),
    ("Tomato Rice", "Dinner", True),
    ("Egg Curry", "Dinner", False),
    ("Dal Fry", "Dinner", True),

    ("Samosa", "Snacks", True),
    ("Veg Sandwich", "Snacks", True),
    ("Tea", "Snacks", True),
    ("Biscuits", "Snacks", True),
    ("Fruit Salad", "Snacks", True),
    ("Mirchi Bajji", "Snacks", True),
    ("Boiled Eggs", "Snacks", False)
]

food_items = []

for i, item in enumerate(food_list, start=1):
    food_items.append({
        "id": f"F{i:04d}",
        "food_name": item[0],
        "category": item[1],
        "is_vegetarian": item[2]
    })


# ==========================================
# 3. WEEKLY MENU PLANS TABLE
# ==========================================

weekly_menu_plans = []

start_date = date(2026, 12, 14)

for i in range(4):

    week_start = start_date + timedelta(days=i * 7)
    week_end = week_start + timedelta(days=6)

    weekly_menu_plans.append({
        "id": f"W{i + 1:04d}",
        "week_start_date": week_start,
        "week_end_date": week_end,
        "created_by": "Mess Manager",
        "status": random.choice([
            "approved", "published", "draft"
        ])
    })


# ==========================================
# 4. DAILY MENUS TABLE
# ==========================================

daily_menus = []

meal_types = ["Breakfast", "Lunch", "Dinner"]

menu_id = 1

for week in weekly_menu_plans:

    for day in range(7):

        menu_date = week["week_start_date"] + timedelta(days=day)

        for meal in meal_types:

            daily_menus.append({
                "id": f"M{menu_id:04d}",
                "weekly_plan_id": week["id"],
                "menu_date": menu_date,
                "meal_type": meal
            })

            menu_id += 1


# ==========================================
# 5. DAILY MENU ITEMS TABLE
# ==========================================

daily_menu_items = []

item_id = 1

for menu in daily_menus:

    matching_foods = [
        food for food in food_items
        if food["category"] == menu["meal_type"]
    ]

    selected_foods = random.sample(matching_foods, 2)

    for food in selected_foods:

        daily_menu_items.append({
            "id": f"MI{item_id:04d}",
            "daily_menu_id": menu["id"],
            "food_item_id": food["id"]
        })

        item_id += 1


# ==========================================
# 6. FOOD FEEDBACK TABLE
# ==========================================

# LLM-assisted sample feedback phrases.
# These are sample comments for synthetic data.

comments = [
    "Food was very tasty and fresh.",
    "The food was too spicy.",
    "Please reduce the amount of oil.",
    "The quantity was good.",
    "The taste was average.",
    "The food quality was excellent.",
    "Please improve the taste.",
    "The food was not fresh.",
    "I enjoyed today's meal.",
    "Please include more vegetables.",
    "The food was too salty.",
    "Good food and excellent service.",
    "The meal was repetitive.",
    "The portion size was not enough.",
    "The food was delicious.",
    "Breakfast was good today.",
    "Lunch was tasty and healthy.",
    "Dinner needs improvement.",
    "Please provide more variety.",
    "The food was properly cooked."
]

# Generate unique resident-menu combinations
feedback_combinations = [
    (resident, menu)
    for resident in residents
    for menu in daily_menus
]

selected_combinations = random.sample(
    feedback_combinations, 500
)

food_feedback = []

for i, (resident, menu) in enumerate(
    selected_combinations, start=1
):

    food_feedback.append({
        "id": f"FB{i:04d}",
        "resident_id": resident["id"],
        "daily_menu_id": menu["id"],
        "rating": random.randint(1, 5),
        "comment": random.choice(comments),
        "feedback_date": menu["menu_date"]
    })


# ==========================================
# SAVE DATA INTO CSV FILES
# ==========================================

datasets = {
    "residents": residents,
    "food_items": food_items,
    "weekly_menu_plans": weekly_menu_plans,
    "daily_menus": daily_menus,
    "daily_menu_items": daily_menu_items,
    "food_feedback": food_feedback
}

print("\nSaving CSV files...")

for name, records in datasets.items():

    df = pd.DataFrame(records)

    file_path = DATA_DIR / f"{name}.csv"

    df.to_csv(file_path, index=False)

    print(f"{name}.csv created: {len(df)} records")


# ==========================================
# DATA VALIDATION
# ==========================================

print("\nChecking data quality...")

# Check unique IDs
for name, records in datasets.items():

    ids = [record["id"] for record in records]

    assert len(ids) == len(set(ids)), (
        f"Duplicate IDs found in {name}"
    )

# Check resident references
resident_ids = {r["id"] for r in residents}
food_ids = {f["id"] for f in food_items}
weekly_ids = {w["id"] for w in weekly_menu_plans}
daily_ids = {m["id"] for m in daily_menus}

assert all(
    menu["weekly_plan_id"] in weekly_ids
    for menu in daily_menus
)

assert all(
    item["daily_menu_id"] in daily_ids
    and item["food_item_id"] in food_ids
    for item in daily_menu_items
)

assert all(
    feedback["resident_id"] in resident_ids
    and feedback["daily_menu_id"] in daily_ids
    and 1 <= feedback["rating"] <= 5
    for feedback in food_feedback
)

# Check dates
assert all(
    week["week_end_date"] >= week["week_start_date"]
    for week in weekly_menu_plans
)

# Check meal types
assert all(
    menu["meal_type"] in [
        "Breakfast", "Lunch", "Dinner", "Snacks"
    ]
    for menu in daily_menus
)

print("All validation checks passed!")


# ==========================================
# FINAL SUMMARY
# ==========================================

print("\n===================================")
print("SYNTHETIC DATA GENERATION COMPLETED")
print("===================================")

total_records = 0

for name, records in datasets.items():

    count = len(records)
    total_records += count

    print(f"{name}.csv : {count} records")

print("-----------------------------------")
print(f"Total records generated: {total_records}")
print(f"Files saved in: {DATA_DIR.resolve()}")
print("===================================")
