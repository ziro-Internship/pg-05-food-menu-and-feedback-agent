
"""Tools registered with the Food Menu Agent."""

from app.tools.example_tool import lookup_record
from app.tools.messaging import send_message

from app.tools.database_lookup import (
    lookup_menu,
    lookup_feedback,
    analyze_feedback,
    submit_feedback,
    get_top_preferred_foods,
    get_lowest_rated_meals,
    generate_menu_recommendations,
    generate_weekly_menu,
)

from app.tools.search import search_food
from app.tools.payments import check_payment_status, simulate_payment
from app.tools.calendar import list_events, schedule_event
from app.tools.documents import search_documents

TOOLS = [
    lookup_record,
    lookup_menu,
    lookup_feedback,
    analyze_feedback,
    submit_feedback,
    get_top_preferred_foods,
    get_lowest_rated_meals,
    generate_menu_recommendations,
    generate_weekly_menu,
    search_food,
    send_message,
    check_payment_status,
    simulate_payment,
    list_events,
    schedule_event,
    search_documents,
]

# Tools that require human approval before execution.
NEEDS_APPROVAL = {
    "send_message",
    "submit_feedback",
    "simulate_payment",
    "schedule_event",
}
