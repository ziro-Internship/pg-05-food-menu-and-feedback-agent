
"""LLM selection and fallback for the PG Food Menu and Feedback Agent.

Features:
- Groq with automatic OfflineLLM fallback.
- Structured output for offline testing.
- Improved intent detection and tool routing.
- Daily and weekly menu lookup.
- Feedback submission and analysis.
- Resident messaging.
- PG document search using RAG.
- Document-grounded offline responses.
- Compatibility with the existing LangGraph tool workflow.
"""

import json
import os
import re
import uuid

from datetime import date, datetime, timedelta
from pathlib import Path

import truststore

truststore.inject_into_ssl()

from dotenv import load_dotenv

from langchain_core.messages import (
    AIMessage,
    BaseMessage,
    HumanMessage,
    ToolMessage,
)


# =========================================================
# 1. ENVIRONMENT CONFIGURATION
# =========================================================

BASE_DIR = Path(__file__).resolve().parents[1]

load_dotenv(BASE_DIR / ".env")


# =========================================================
# 2. DOCUMENT QUESTION DETECTION
# =========================================================
DOCUMENT_QUERY_PATTERNS = (
    r"\bguidelines?\b",
    r"\bpolic(?:y|ies)\b",
    r"\brules?\b",
    r"\bregulations?\b",
    r"\bprocedures?\b",
    r"\bapproval\s+process\b",
    r"\bapproval\s+policy\b",
    r"\bwho\s+can\s+approve\b",
    r"\bwho\s+is\s+authorized\b",
    r"\brequires?\s+approval\b",
    r"\bpermission\s+policy\b",
    r"\bauthorization\s+process\b",
    r"\brequirements?\b",
    r"\beligibility\b",
    r"\bterms?\s+and\s+conditions\b",
    r"\bpg\s+documents?\b",
    r"\bpg\s+polic(?:y|ies)\b",
    r"\bpg\s+rules?\b",
    r"\bpg\s+guidelines?\b",
    r"\bpg\s+requirements?\b",
    r"\bhow\s+does\s+the\s+pg\b",
    r"\bwhat\s+does\s+the\s+pg\b",
    r"\baccording\s+to\s+the\s+pg\b",
    r"\baccording\s+to\s+(?:the\s+)?(?:document|documents|policy|guidelines)\b",
    r"\bwhat\s+is\s+the\s+process\b",
    r"\bhow\s+can\s+i\s+submit\s+(?:my\s+)?feedback\b",
    r"\bwho\s+can\s+submit\s+feedback\b",
    r"\bwho\s+is\s+eligible\b",
    r"\bwhat\s+are\s+the\s+requirements\b",
    r"\bwhat\s+is\s+allowed\b",
    r"\bwhat\s+is\s+not\s+allowed\b",
    r"\bwhat\s+are\s+the\s+resident\s+rules\b",
)


def _is_document_question(text: str) -> bool:
    """Identify questions that should retrieve PG documents."""

    if not text:
        return False

    return any(
        re.search(pattern, text, re.IGNORECASE)
        for pattern in DOCUMENT_QUERY_PATTERNS
    )


# =========================================================
# 3. DOCUMENT RESULT FORMATTING
# =========================================================

def _format_document_result(content) -> str:
    """Format flat and section-based document search results.

    Supports:
    - New nested section-based retrieval results.
    - Older flat document retrieval results.

    Answers are based only on retrieved document content.
    """

    if isinstance(content, (list, dict)):
        data = content

    else:
        try:
            data = json.loads(str(content))

        except (
            json.JSONDecodeError,
            TypeError,
            ValueError,
        ):
            return (
                "Here is what I found in the PG documents:\n\n"
                f"{content}"
            )

    if isinstance(data, dict):
        data = [data]

    if not isinstance(data, list):
        return (
            "No relevant PG document information found."
        )

    results = []
    seen = set()

    for document in data:

        if not isinstance(document, dict):
            continue

        filename = document.get(
            "filename",
            "PG document",
        )

        matches = document.get(
            "matches",
            [],
        )

        if not isinstance(matches, list):
            continue

        for match in matches:

            if not isinstance(match, dict):
                continue

            # New nested section-based structure.
            nested_matches = match.get("matches")

            if isinstance(nested_matches, list):

                section = match.get(
                    "heading",
                    "",
                )

                line_items = nested_matches

            else:

                # Older flat result structure.
                section = ""
                line_items = [match]

            for item in line_items:

                if not isinstance(item, dict):
                    continue

                line = item.get("line")
                text = item.get("text", "")

                if not isinstance(text, str):
                    continue

                text = text.strip()

                if not text or text in seen:
                    continue

                seen.add(text)

                location = (
                    f" (line {line})"
                    if line is not None
                    else ""
                )

                heading = (
                    f"[{section}] "
                    if section
                    else ""
                )

                results.append(
                    f"- {heading}{text}\n"
                    f"  Source: {filename}{location}"
                )

    if not results:

        return (
            "I searched the available PG documents, but I could "
            "not find a matching guideline.\n\n"
            "Please check whether the required information "
            "is available in the PG documents."
        )

    return (
        "According to the available PG document(s):\n\n"
        + "\n\n".join(results)
    )


# =========================================================
# 4. DATE EXTRACTION
# =========================================================

def _extract_requested_date(text: str) -> str:
    """Extract a requested date from the user's message."""

    today = date.today()

    date_match = re.search(
        r"\b\d{4}-\d{2}-\d{2}\b",
        text,
    )

    if date_match:

        requested = date_match.group()

        try:
            datetime.strptime(
                requested,
                "%Y-%m-%d",
            )

            return requested

        except ValueError:
            return ""

    lower = text.lower()

    if re.search(r"\btoday\b", lower):
        return today.isoformat()

    if re.search(r"\btomorrow\b", lower):
        return (
            today + timedelta(days=1)
        ).isoformat()

    if re.search(r"\byesterday\b", lower):
        return (
            today - timedelta(days=1)
        ).isoformat()

    return ""


# =========================================================
# 5. MEAL TYPE EXTRACTION
# =========================================================

def _extract_meal_type(text: str) -> str:
    """Extract a meal type only when exactly one is requested.

    If the user requests multiple meals, return an empty
    string so lookup_menu can retrieve all meals.

    Examples:
    - Breakfast menu -> Breakfast
    - Lunch menu -> Lunch
    - Dinner menu -> Dinner
    - Breakfast, lunch and dinner -> ""
    - Today's menu -> ""
    """

    meals = [
        "breakfast",
        "lunch",
        "dinner",
    ]

    detected_meals = [
        meal
        for meal in meals
        if re.search(
            rf"\b{meal}\b",
            text,
            re.IGNORECASE,
        )
    ]

    if len(detected_meals) == 1:
        return detected_meals[0].title()

    return ""


# =========================================================
# 6. INTENT DETECTION
# =========================================================

def _detect_intent(text: str) -> str:
    """Identify the user's primary intent."""

    if not text:
        return "general"

    lower = text.lower().strip()

    # Document questions have priority.
    if _is_document_question(text):
        return "record_lookup"

    # Greeting.
    if re.search(
        r"\b(hello|hi|hey)\b",
        lower,
    ) or lower in [
        "good morning",
        "good afternoon",
        "good evening",
    ]:
        return "greeting"

    # Weekly menu planning.
    if any(
        phrase in lower
        for phrase in [
            "weekly menu",
            "weekly food menu",
            "weekly meal plan",
            "weekly food plan",
            "menu for the week",
            "food plan for the week",
            "generate weekly",
            "generate a weekly",
            "next seven days",
            "next 7 days",
            "7-day menu",
            "7 day menu",
            "create a weekly menu",
            "prepare a weekly menu",
            "plan for the next week",
        ]
    ):
        return "menu_planning"

    # Menu lookup.
    if any(
        phrase in lower
        for phrase in [
            "menu",
            "food schedule",
            "what food",
            "what are we eating",
            "what will we eat",
            "today's meal",
            "todays meal",
        ]
    ):
        return "menu_lookup"

    # Feedback submission or food feedback.
    if re.search(
        r"\b(?:submit|add|give|record|send)\s+"
        r"(?:(?:my|food)\s+)*feedback\b",
        lower,
    ):
        return "food_feedback"

    if any(
        word in lower
        for word in [
            "feedback",
            "rating",
            "stars",
            "review",
            "complaint",
            "delicious",
            "tasty",
            "bad food",
            "poor food",
        ]
    ):
        return "food_feedback"

    # Messaging.
    if re.search(
        r"\b(send|message|notify)\b",
        lower,
    ):
        return "messaging"

    # Record lookup.
    if any(
        phrase in lower
        for phrase in [
            "find",
            "look up",
            "search",
            "show me",
        ]
    ):
        return "record_lookup"

    return "general"


# =========================================================
# 7. STRUCTURED OUTPUT TOOL REQUIREMENT
# =========================================================

def _requires_tool(
    text: str,
    intent: str,
) -> bool:
    """Determine whether the request requires a tool."""

    if not text:
        return False

    lower = text.lower()

    if intent in {
        "menu_lookup",
        "menu_planning",
        "record_lookup",
        "messaging",
    }:
        return True

    if _is_document_question(text):
        return True

    if intent == "food_feedback":

        # Food feedback conversations can be ordinary
        # conversations, but actual data requests need tools.

        if re.search(
            r"\b(?:submit|add|give|record|send)\s+"
            r"(?:(?:my|food)\s+)*feedback\b",
            lower,
        ):
            return True

        if any(
            phrase in lower
            for phrase in [
                "show feedback",
                "find feedback",
                "lookup feedback",
                "look up feedback",
                "feedback history",
                "feedback analysis",
                "analyze feedback",
                "analyse feedback",
                "feedback statistics",
                "feedback trends",
                "common complaints",
                "average rating",
                "sentiment analysis",
            ]
        ):
            return True

    return False


# =========================================================
# 8. OFFLINE STRUCTURED OUTPUT
# =========================================================

class OfflineStructuredLLM:
    """Rule-based structured output for offline testing."""

    def __init__(self, schema):
        self.schema = schema

    def invoke(
        self,
        messages: list[BaseMessage],
    ):

        text = ""

        for message in reversed(messages):

            if isinstance(message, HumanMessage):

                text = message.content

                if not isinstance(text, str):
                    text = str(text)

                break

        lower = text.lower()

        # Intent detection.
        intent = _detect_intent(text)

        # Sentiment detection.
        positive_words = [
            "love",
            "excellent",
            "great",
            "good",
            "delicious",
            "tasty",
            "amazing",
            "wonderful",
            "yummy",
        ]

        negative_words = [
            "bad",
            "poor",
            "hate",
            "terrible",
            "worst",
            "awful",
            "disappointing",
        ]

        has_positive = any(
            word in lower
            for word in positive_words
        )

        has_negative = any(
            word in lower
            for word in negative_words
        )

        if has_positive and has_negative:
            sentiment = "mixed"

        elif has_positive:
            sentiment = "positive"

        elif has_negative:
            sentiment = "negative"

        else:
            sentiment = "unknown"

        # Rating detection.
        rating_match = re.search(
            r"\b([1-5])\s*(?:/5|stars?|rating)\b",
            lower,
        )

        rating = (
            int(rating_match.group(1))
            if rating_match
            else None
        )

        # Food item detection.
        food_items = [
            "paneer",
            "rice",
            "dosa",
            "idli",
            "chapati",
            "roti",
            "chicken",
            "biryani",
            "dal",
            "sambar",
            "curd",
            "vegetables",
            "upma",
            "poha",
            "fish",
        ]

        food_item = next(
            (
                item.title()
                for item in food_items
                if re.search(
                    rf"\b{re.escape(item)}\b",
                    lower,
                )
            ),
            None,
        )

        requires_tool = _requires_tool(
            text,
            intent,
        )

        return self.schema(
            intent=intent,
            sentiment=sentiment,
            food_item=food_item,
            rating=rating,
            requires_tool=requires_tool,
            response=(
                "I can help with your PG food menu, "
                "food feedback, tenant preferences "
                "and PG document questions."
            ),
        )


# =========================================================
# 9. TOOL CALL HELPER
# =========================================================

def _call(
    name: str,
    args: dict,
) -> AIMessage:
    """Create a LangChain-compatible tool call."""

    return AIMessage(
        content="",
        tool_calls=[
            {
                "name": name,
                "args": args,
                "id": f"call_{uuid.uuid4().hex[:8]}",
                "type": "tool_call",
            }
        ],
    )


# =========================================================
# 10. OFFLINE LLM
# =========================================================

class OfflineLLM:
    """Rule-based stand-in for the Food Menu Agent."""

    def bind_tools(self, _tools):
        return self

    def with_structured_output(
        self,
        schema,
        **kwargs,
    ):
        return OfflineStructuredLLM(schema)

    def invoke(
        self,
        messages: list[BaseMessage],
    ) -> AIMessage:

        if not messages:

            return AIMessage(
                content="Please enter a message."
            )

        last = messages[-1]

        # -------------------------------------------------
        # HANDLE TOOL RESULTS
        # -------------------------------------------------

        if isinstance(last, ToolMessage):

            tool_name = getattr(
                last,
                "name",
                None,
            )

            if tool_name == "search_documents":

                return AIMessage(
                    content=_format_document_result(
                        last.content
                    )
                )

            return AIMessage(
                content=(
                    "Here is what I found:\n\n"
                    f"{last.content}"
                )
            )

        # Get latest user message.
        text = ""

        for message in reversed(messages):

            if isinstance(message, HumanMessage):

                text = message.content

                if not isinstance(text, str):
                    text = str(text)

                break

        if not text.strip():

            return AIMessage(
                content="Please enter a valid message."
            )

        lower = text.lower().strip()

        today = date.today()

        requested_date = _extract_requested_date(
            text
        )

        meal_type = _extract_meal_type(
            text
        )

        # -------------------------------------------------
        # 1. PG DOCUMENT SEARCH / RAG
        # -------------------------------------------------

        # Document retrieval takes priority over other
        # feedback and menu routing.

        if _is_document_question(text):

            return _call(
                "search_documents",
                {
                    "query": text,
                },
            )

        # -------------------------------------------------
        # 2. SUBMIT FOOD FEEDBACK
        # -------------------------------------------------

        submit_request = bool(
            re.search(
                r"\b(?:submit|add|give|record|send)\s+"
                r"(?:(?:my|food)\s+)*feedback\b",
                lower,
            )
        )

        if submit_request:

            resident = re.search(
                r"\bR\d{4}\b",
                text,
                re.IGNORECASE,
            )

            rating_match = re.search(
                r"\brating\s*[:=]?\s*([1-5])\b",
                text,
                re.IGNORECASE,
            )

            meal_match = re.search(
                r"\b(breakfast|lunch|dinner)\b",
                text,
                re.IGNORECASE,
            )

            comment_match = re.search(
                r"\bcomment\s*[:=]\s*(.+?)\s*$",
                text,
                re.IGNORECASE | re.DOTALL,
            )

            comment = (
                comment_match.group(1).strip()
                if comment_match
                else ""
            )

            missing = []

            if not resident:
                missing.append("Resident ID")

            if not meal_match:
                missing.append("Meal type")

            if not rating_match:
                missing.append("Rating (1 to 5)")

            if not comment:
                missing.append("Feedback comment")

            if missing:

                return AIMessage(
                    content=(
                        "I can help you submit your food feedback.\n\n"
                        "Please provide the following details:\n"
                        + "\n".join(
                            f"- {item}"
                            for item in missing
                        )
                        + "\n\nRequired information:\n"
                        "- Resident ID (example: R0019)\n"
                        "- Meal type (Breakfast, Lunch or Dinner)\n"
                        "- Rating (1 to 5)\n"
                        "- Feedback comment\n\n"
                        "Example:\n"
                        "Submit feedback: Resident ID R0019, "
                        "Meal: Lunch, Rating: 5, "
                        "Comment: Today's lunch was tasty."
                    )
                )

            return _call(
                "submit_feedback",
                {
                    "resident_id": resident.group().upper(),
                    "meal_type": meal_match.group(1).title(),
                    "rating": int(rating_match.group(1)),
                    "comment": comment,
                    "menu_date": (
                        requested_date
                        or today.isoformat()
                    ),
                },
            )

        # -------------------------------------------------
        # 3. SEND MESSAGE
        # -------------------------------------------------

        send_request = re.search(
            r"^(?:please\s+)?send\s+(?:a\s+)?message\s+"
            r"to\s+(.+?)\s+"
            r"(?:about|saying|that)\s+(.+)$",
            text,
            re.IGNORECASE | re.DOTALL,
        )

        short_send_request = re.search(
            r"^(?:please\s+)?send\s+([^:]+?)\s*:\s*(.+)$",
            text,
            re.IGNORECASE | re.DOTALL,
        )

        if send_request or short_send_request:

            if send_request:

                recipient = (
                    send_request.group(1).strip()
                )

                message_text = (
                    send_request.group(2).strip()
                )

            else:

                recipient = (
                    short_send_request.group(1).strip()
                )

                message_text = (
                    short_send_request.group(2).strip()
                )

            return _call(
                "send_message",
                {
                    "to": recipient,
                    "text": message_text,
                },
            )

        # -------------------------------------------------
        # 4. TOP PREFERRED FOODS
        # -------------------------------------------------

        preferred_food_request = any(
            phrase in lower
            for phrase in [
                "most preferred foods",
                "top preferred foods",
                "preferred foods",
                "most popular foods",
                "popular foods",
                "favorite foods",
                "favourite foods",
                "foods preferred by tenants",
                "foods liked by tenants",
                "tenant food preferences",
                "most preferred by tenants",
                "foods are most preferred",
                "which foods do tenants prefer",
                "which food do tenants prefer",
                "what foods do tenants prefer",
                "foods tenants prefer",
                "tenants prefer",
                "tenant preferences",
                "which foods are preferred",
                "which food is preferred",
            ]
        )

        if preferred_food_request:

            return _call(
                "get_top_preferred_foods",
                {
                    "limit": 5,
                },
            )

        # -------------------------------------------------
        # 5. LOWEST-RATED MEALS
        # -------------------------------------------------

        lowest_rated_request = any(
            phrase in lower
            for phrase in [
                "lowest rated",
                "lowest-rated",
                "lowest rating",
                "worst rated",
                "worst-rated",
                "poorly rated",
                "least rated",
                "received the lowest",
                "meals with lowest",
                "which meals received the lowest",
                "lowest rated meals",
                "meals with the worst ratings",
            ]
        )

        if lowest_rated_request:

            return _call(
                "get_lowest_rated_meals",
                {
                    "menu_date": requested_date,
                },
            )

        # -------------------------------------------------
        # 6. MENU IMPROVEMENT RECOMMENDATIONS
        # -------------------------------------------------

        menu_improvement_request = any(
            phrase in lower
            for phrase in [
                "suggest improvements",
                "menu improvements",
                "improve next week's menu",
                "improve next week menu",
                "recommend menu changes",
                "menu recommendations",
                "based on feedback",
                "improve the food",
                "improve food quality",
                "how can we improve the menu",
                "what should we improve",
                "suggest menu changes",
                "recommend improvements",
                "improvements for next week",
                "suggest improvements for next week",
                "recommend improvements for next week",
                "improve the next week's menu",
                "what changes should we make to the menu",
                "how should we improve next week's menu",
            ]
        )

        if menu_improvement_request:

            return _call(
                "generate_menu_recommendations",
                {},
            )

        # -------------------------------------------------
        # 7. VEGETARIAN / NON-VEGETARIAN SEARCH
        # -------------------------------------------------

        non_vegetarian_request = re.search(
            r"\b(non[\s-]?vegetarian|non[\s-]?veg)\b",
            lower,
        )

        vegetarian_request = re.search(
            r"\b(vegetarian|veg)\b",
            lower,
        )

        if non_vegetarian_request:

            return _call(
                "lookup_menu",
                {
                    "non_vegetarian_only": True,
                    "limit": 21,
                },
            )

        if vegetarian_request:

            return _call(
                "lookup_menu",
                {
                    "vegetarian_only": True,
                    "limit": 21,
                },
            )

        # -------------------------------------------------
        # 8. FOOD SEARCH BY NAME
        # -------------------------------------------------

        food_search = re.search(
            r"^(?:please\s+)?"
            r"(?:search|find|show|look for|list)"
            r"\s+(?:me\s+)?"
            r"(?:(?:food|foods)\s+)?"
            r"(?:items?\s+)?"
            r"(?:named|called|for)\s+(.+)$",
            text,
            re.IGNORECASE,
        )

        if food_search:

            query = food_search.group(
                1
            ).strip(" .?!")

            if query:

                return _call(
                    "lookup_menu",
                    {
                        "food_name": query,
                        "limit": 21,
                    },
                )

        # -------------------------------------------------
        # 9. DIRECT FOOD SEARCH
        # -------------------------------------------------


        # -------------------------------------------------
        # 9. DIRECT FOOD SEARCH
        # -------------------------------------------------

        direct_food = re.search(
            r"^(?:please\s+)?"
            r"(?:do you have|is there|find(?: me)?|"
            r"search(?: for)?|look for|show(?: me)?|list)"
            r"\s+(.+)$",
            text,
            re.IGNORECASE,
        )

        if direct_food:

            query = direct_food.group(
                1
            ).strip(" .?!")

            excluded_terms = [
                "feedback",
                "review",
                "complaint",
                "menu",
                "record",
                "message",
                "rating",
                "sentiment",
            ]

            food_terms = [
                "paneer",
                "rice",
                "dosa",
                "idli",
                "chapati",
                "roti",
                "chicken",
                "biryani",
                "dal",
                "sambar",
                "curd",
                "vegetable",
                "upma",
                "poha",
                "fish",
                "food",
                "meal",
                "breakfast",
                "lunch",
                "dinner",
                "paratha",
                "pulao",
                "noodles",
                "pizza",
                "burger",
                "egg",
                "milk",
                "tea",
                "coffee",
            ]

            is_food_search = any(
                re.search(
                    rf"\b{re.escape(term)}\b",
                    query,
                    re.IGNORECASE,
                )
                for term in food_terms
            )

            is_excluded = any(
                term in query.lower()
                for term in excluded_terms
            )

            if query and not is_excluded:

                if is_food_search:

                    return _call(
                        "lookup_menu",
                        {
                            "food_name": query,
                            "limit": 21,
                        },
                    )

                else:

                    return _call(
                        "lookup_record",
                        {
                            "query": query,
                        },
                    )


       
        # -------------------------------------------------
        # 10. FEEDBACK ANALYSIS
        # -------------------------------------------------

        analysis_request = any(
            phrase in lower
            for phrase in [
                "analyze feedback",
                "analyse feedback",
                "analyze today's feedback",
                "analyse today's feedback",
                "analyze the feedback",
                "analyse the feedback",
                "analyze tenant feedback",
                "analyse tenant feedback",
                "feedback analysis",
                "feedback statistics",
                "feedback trends",
                "sentiment analysis",
                "sentiment",
                "common complaints",
                "most common complaints",
                "most common food complaints",
                "common food complaints",
                "food complaints",
                "main food complaints",
                "frequent complaints",
                "what are the common complaints",
                "average rating",
                "feedback summary",
                "feedback report",
                "analyze feedback report",
                "analyse feedback report",
                "analyze food ratings",
                "analyse food ratings",
                "show feedback analysis",
                "analyze the food feedback",
            ]
        )

        if analysis_request:

            return _call(
                "analyze_feedback",
                {
                    "menu_date": requested_date,
                    "meal_type": meal_type,
                },
            )

        # -------------------------------------------------
        # 11. WEEKLY MENU GENERATION
        # -------------------------------------------------

        weekly_menu_request = any(
            phrase in lower
            for phrase in [
                "weekly menu",
                "weekly food menu",
                "generate a weekly",
                "generate weekly",
                "next seven days",
                "next 7 days",
                "next seven-day",
                "next 7-day",
                "7-day menu",
                "7 day menu",
                "menu for the week",
                "food plan for the week",
                "weekly food plan",
                "weekly meal plan",
                "plan for the next week",
                "create a weekly menu",
                "prepare a weekly menu",
            ]
        )

        if weekly_menu_request:

            return _call(
                "generate_weekly_menu",
                {},
            )

        # -------------------------------------------------
        # 12. TENANT FEEDBACK LOOKUP
        # -------------------------------------------------

        feedback_request = any(
            word in lower
            for word in [
                "feedback",
                "reviews",
                "complaints",
                "tenant comments",
            ]
        )

        if feedback_request:

            return _call(
                "lookup_feedback",
                {
                    "menu_date": (
                        requested_date
                        or today.isoformat()
                    ),
                    "meal_type": meal_type,
                    "limit": 10,
                },
            )

        # -------------------------------------------------
        # 13. DAILY FOOD MENU LOOKUP
        # -------------------------------------------------

        menu_request = any(
            word in lower
            for word in [
                "menu",
                "food schedule",
                "what food",
                "what are we eating",
                "what will we eat",
                "today's meal",
                "todays meal",
            ]
        )

        if menu_request:

            return _call(
                "lookup_menu",
                {
                    "menu_date": (
                        requested_date
                        or today.isoformat()
                    ),
                    "meal_type": meal_type,
                    "limit": 21,
                },
            )

        # -------------------------------------------------
        # 14. GENERIC RECORD LOOKUP
        # -------------------------------------------------

        found = re.search(
            r"(?:find|look ?up|search for)\s+(.+)",
            text,
            re.IGNORECASE,
        )

        if found:

            return _call(
                "lookup_record",
                {
                    "query": found.group(
                        1
                    ).strip(" .?!")
                },
            )

        # -------------------------------------------------
        # 15. POSITIVE FOOD CONVERSATION
        # -------------------------------------------------

        positive_food_words = [
            "tasty",
            "delicious",
            "yummy",
            "great food",
            "good food",
            "enjoyed the food",
        ]

        if any(
            word in lower
            for word in positive_food_words
        ):

            return AIMessage(
                content=(
                    "That's great to hear! I'm glad you "
                    "enjoyed your meal.\n\n"
                    "If you want to submit this as official "
                    "feedback, please provide your Resident ID, "
                    "meal type, rating and comment."
                )
            )

        # -------------------------------------------------
        # 16. NEGATIVE FOOD CONVERSATION
        # -------------------------------------------------

        negative_food_words = [
            "bad food",
            "not tasty",
            "too salty",
            "too spicy",
            "cold food",
            "poor quality",
        ]

        if any(
            word in lower
            for word in negative_food_words
        ):

            return AIMessage(
                content=(
                    "I'm sorry to hear that you didn't enjoy "
                    "your meal.\n\n"
                    "You can submit your feedback so the PG "
                    "management can review your concern."
                )
            )

        # -------------------------------------------------
        # 17. GREETING
        # -------------------------------------------------

        if re.search(
            r"\b(hello|hi|hey)\b",
            lower,
        ) or lower in [
            "good morning",
            "good afternoon",
            "good evening",
        ]:

            return AIMessage(
                content=(
                    "Hello! Welcome to the PG Food Menu "
                    "Assistant.\n\n"
                    "I can help you check daily menus, "
                    "search food, retrieve tenant feedback "
                    "and analyze food ratings."
                )
            )

        # -------------------------------------------------
        # 18. GENERAL HELP
        # -------------------------------------------------

        return AIMessage(
            content=(
                "I am your PG Food Menu Assistant.\n\n"
                "You can ask me to:\n"
                "1. Show today's food menu.\n"
                "2. Search for dosa or other food items.\n"
                "3. Find vegetarian food.\n"
                "4. Find non-vegetarian food.\n"
                "5. Show tenant feedback.\n"
                "6. Analyze feedback and ratings.\n"
                "7. Find the top preferred foods.\n"
                "8. Find the lowest-rated meals.\n"
                "9. Suggest menu improvements based on feedback.\n"
                "10. Generate a weekly menu using tenant feedback.\n"
                "11. Search PG guidelines and documents.\n"
                "12. Submit feedback (requires approval).\n"
                "13. Send a message (requires approval)."
            )
        )


# =========================================================
# 11. GROQ + OFFLINE FALLBACK
# =========================================================

class FallbackLLM:
    """Uses Groq first and falls back to OfflineLLM."""

    def __init__(
        self,
        primary,
        fallback,
    ):

        self.primary = primary
        self.fallback = fallback

    def bind_tools(self, tools):
        """Bind available tools to both LLM implementations."""

        if self.primary is not None:

            try:
                self.primary = self.primary.bind_tools(
                    tools
                )

            except Exception as error:

                print(
                    f"Groq tool binding failed: {error}"
                )

                self.primary = None

        self.fallback = self.fallback.bind_tools(
            tools
        )

        return self

    def with_structured_output(
        self,
        schema,
        **kwargs,
    ):
        """Enable structured output with fallback support."""

        primary = None

        if self.primary is not None:

            try:
                primary = self.primary.with_structured_output(
                    schema,
                    **kwargs,
                )

            except Exception as error:

                print(
                    "Groq structured output unavailable: "
                    f"{error}"
                )

        fallback = self.fallback.with_structured_output(
            schema,
            **kwargs,
        )

        return FallbackLLM(
            primary=primary,
            fallback=fallback,
        )

    def invoke(
        self,
        messages,
        **kwargs,
    ):
        """Invoke Groq and fall back when it fails."""

        if self.primary is not None:

            try:

                return self.primary.invoke(
                    messages,
                    **kwargs,
                )

            except Exception as error:

                print(
                    f"\nGroq request failed: {error}"
                )

                print(
                    "Switching to OfflineLLM."
                )

                self.primary = None

        return self.fallback.invoke(
            messages,
            **kwargs,
        )


# =========================================================
# 12. LLM INITIALIZATION
# =========================================================

def get_llm():
    """Initialize Groq with automatic OfflineLLM fallback."""

    model = os.getenv(
        "LLM_MODEL",
        "",
    ).strip()

    if not model:

        print(
            "Using OfflineLLM."
        )

        return OfflineLLM()

    try:

        from langchain.chat_models import init_chat_model

        llm = init_chat_model(
            model,
            temperature=0,
        )

        print(
            f"Groq configured: {model}"
        )

        print(
            "Offline fallback enabled."
        )

        return FallbackLLM(
            primary=llm,
            fallback=OfflineLLM(),
        )

    except Exception as error:

        print(
            f"Groq initialization failed: {error}"
        )

        print(
            "Switching to OfflineLLM."
        )

        return OfflineLLM()


# =========================================================
# 13. STRUCTURED LLM INITIALIZATION
# =========================================================

def get_structured_llm(schema):
    """Return an LLM configured for structured output."""

    model = get_llm()

    return model.with_structured_output(
        schema
    )
