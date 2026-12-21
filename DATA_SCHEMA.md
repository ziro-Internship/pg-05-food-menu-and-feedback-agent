# Data schema (Day 3)

All data is synthetic. No real people.

## Tables

### 1. residents

Stores basic information about PG residents.

| Field | Type | Example | Notes |
|---|---|---|---|
| id | text | R0001 | Primary key |
| name | text | Ananya Rao | Fake name |
| room_number | text | A101 | PG room number |
| city | text | Hyderabad | City |
| status | text | active | Resident status |

### 2. food_items

Stores the available food items.

| Field | Type | Example | Notes |
|---|---|---|---|
| id | text | F0001 | Primary key |
| food_name | text | Idli | Food name |
| category | text | Breakfast | Breakfast/Lunch/Dinner/Snacks |
| is_vegetarian | boolean | true | Vegetarian status |

### 3. weekly_menu_plans

Stores weekly menu planning details.

| Field | Type | Example | Notes |
|---|---|---|---|
| id | text | W0001 | Primary key |
| week_start_date | date | 2026-12-14 | Starting date |
| week_end_date | date | 2026-12-20 | Ending date |
| created_by | text | Mess Manager | Plan creator |
| status | text | approved | Draft/Approved/Published |

### 4. daily_menus

Stores the daily meal schedules.

| Field | Type | Example | Notes |
|---|---|---|---|
| id | text | M0001 | Primary key |
| weekly_plan_id | text | W0001 | Foreign key |
| menu_date | date | 2026-12-14 | Menu date |
| meal_type | text | Breakfast | Meal type |

### 5. daily_menu_items

Connects food items with daily menus.

| Field | Type | Example | Notes |
|---|---|---|---|
| id | text | MI0001 | Primary key |
| daily_menu_id | text | M0001 | Foreign key |
| food_item_id | text | F0001 | Foreign key |

### 6. food_feedback

Stores food ratings and comments from residents.

| Field | Type | Example | Notes |
|---|---|---|---|
| id | text | FB0001 | Primary key |
| resident_id | text | R0001 | Foreign key |
| daily_menu_id | text | M0001 | Foreign key |
| rating | integer | 4 | Rating from 1 to 5 |
| comment | text | Food was tasty | Resident feedback |
| feedback_date | date | 2026-12-14 | Feedback date |

## Sample rows

### residents

| id | name | room_number | city | status |
|---|---|---|---|---|
| R0001 | Ananya Rao | A101 | Hyderabad | active |
| R0002 | Rahul Kumar | A102 | Hyderabad | active |
| R0003 | Priya Sharma | B101 | Hyderabad | active |

### food_items

| id | food_name | category | is_vegetarian |
|---|---|---|---|
| F0001 | Idli | Breakfast | true |
| F0002 | Dosa | Breakfast | true |
| F0003 | Vegetable Rice | Lunch | true |
| F0004 | Chapati | Dinner | true |

### weekly_menu_plans

| id | week_start_date | week_end_date | created_by | status |
|---|---|---|---|---|
| W0001 | 2026-12-14 | 2026-12-20 | Mess Manager | approved |
| W0002 | 2026-12-21 | 2026-12-27 | Mess Manager | draft |

### daily_menus

| id | weekly_plan_id | menu_date | meal_type |
|---|---|---|---|
| M0001 | W0001 | 2026-12-14 | Breakfast |
| M0002 | W0001 | 2026-12-14 | Lunch |
| M0003 | W0001 | 2026-12-14 | Dinner |

### daily_menu_items

| id | daily_menu_id | food_item_id |
|---|---|---|
| MI0001 | M0001 | F0001 |
| MI0002 | M0001 | F0002 |
| MI0003 | M0002 | F0003 |
| MI0004 | M0003 | F0004 |

### food_feedback

| id | resident_id | daily_menu_id | rating | comment | feedback_date |
|---|---|---|---|---|---|
| FB0001 | R0001 | M0001 | 4 | Food was tasty | 2026-12-14 |
| FB0002 | R0002 | M0001 | 3 | Idli was average | 2026-12-14 |
| FB0003 | R0003 | M0002 | 5 | Lunch was excellent | 2026-12-14 |
| FB0004 | R0001 | M0003 | 2 | Food was too spicy | 2026-12-14 |

## How tables connect

- daily_menus.weekly_plan_id -> weekly_menu_plans.id
- daily_menu_items.daily_menu_id -> daily_menus.id
- daily_menu_items.food_item_id -> food_items.id
- food_feedback.resident_id -> residents.id
- food_feedback.daily_menu_id -> daily_menus.id

## Data validation rules

1. All IDs must be unique.
2. Food ratings must be between 1 and 5.
3. All foreign keys must reference existing records.
4. Meal types must be Breakfast, Lunch, Dinner or Snacks.
5. All sample data must be synthetic.
6. Weekly menu end date must not be earlier than its start date.

## How the agent uses this data

- Collect food feedback from PG residents.
- Identify highly rated and poorly rated food items.
- Understand residents' food preferences.
- Calculate average food ratings.
- Help mess managers plan weekly menus.
- Suggest food rotation to reduce repetitive menus.