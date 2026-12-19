
"""Food Menu and Feedback Agent tools."""

from app.tools.example_tool import (
    get_menu,
    submit_feedback,
    get_feedback_summary
)

TOOLS = [
    get_menu,
    submit_feedback,
    get_feedback_summary
]

# Actions that modify data require human approval.
NEEDS_APPROVAL = {
    "submit_feedback"
}
