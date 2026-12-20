
"""Tools registered with the Food Menu Agent."""

from app.tools.example_tool import lookup_record, send_message
from app.tools.database_lookup import lookup_menu, lookup_feedback
from app.tools.search import search_food

TOOLS = [
    lookup_record,
    lookup_menu,
    lookup_feedback,
    search_food,
    send_message,
]

# Tools requiring human approval before execution.
NEEDS_APPROVAL = {"send_message"}
