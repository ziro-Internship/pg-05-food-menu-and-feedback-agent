# Data Card – Day 4: Synthetic Data Generation

## What
This dataset represents a simulated Paying Guest (PG) accommodation food management system. It contains information about residents, food items, weekly menu plans, daily menus, menu items, and resident food feedback.

The data is designed to support the Food Menu & Feedback Agent, which helps PG owners and mess managers understand food preferences, collect feedback, and plan better weekly menus.

## How Made
- Generated using Python.
- Faker library with the `en_IN` locale was used to generate realistic Indian-style synthetic names and related information.
- Random seed: `42` for reproducibility.
- Generation script: `generate_data.py`.
- Feedback comments are predefined synthetic examples.
- No real resident information or private personal data was used.
- No LLM-generated data was used.

## Rows

The datasets contain the following expected records:

| CSV File | Expected Rows |
|---|---:|
| residents.csv | 50 |
| food_items.csv | 30 |
| weekly_menu_plans.csv | 4 |
| daily_menus.csv | 84 |
| daily_menu_items.csv | 168 |
| food_feedback.csv | 501 |
| **Total** | **837** |

## Real Data?
No. All names, identifiers, food records, menu details, ratings, and feedback records are synthetic.

No real PG resident or customer data is included.

## Known Gaps
- The dataset does not represent actual PG resident behavior.
- Food preferences and feedback patterns are simulated.
- Food ratings may not reflect real customer satisfaction.
- Food prices and menu costs may differ from actual market prices.
- The dataset does not cover every regional food preference.
- Real-world feedback may contain more complex opinions and suggestions.

## Intended Use
This dataset is intended for:
- Testing the Food Menu & Feedback Agent.
- Understanding resident food preferences.
- Analyzing food ratings and feedback.
- Supporting weekly menu planning.
- Demonstrating synthetic data integration and agent workflows.

It should not be treated as real-world customer research or used to make actual business decisions.