
"""Picks the language model (Day 8).
Supports Groq with automatic OfflineLLM fallback.
Also supports Pydantic structured output for offline testing.
"""

import os
import re
import uuid
from pathlib import Path
from datetime import date, timedelta

import truststore
truststore.inject_into_ssl()

from dotenv import load_dotenv
from langchain_core.messages import (
    AIMessage,
    BaseMessage,
    HumanMessage,
    ToolMessage,
)

# Load environment variables from project root
BASE_DIR = Path(__file__).resolve().parents[1]
load_dotenv(BASE_DIR / ".env")


class OfflineStructuredLLM:
    """Rule-based structured output for offline testing."""

    def __init__(self, schema):
        self.schema = schema

    def invoke(self, messages: list[BaseMessage]):
        last = messages[-1]

        text = last.content if isinstance(last, HumanMessage) else ""
        text = text if isinstance(text, str) else str(text)
        lower = text.lower()

        # Detect intent
        if re.search(r"\b(hello|hi|hey)\b", lower):
            intent = "greeting"

        elif any(word in lower for word in [
            "feedback", "rating", "stars",
            "excellent", "delicious", "tasty",
            "bad food", "poor food",
        ]):
            intent = "food_feedback"

        elif "menu" in lower:
            intent = "menu_lookup"

        elif any(word in lower for word in ["weekly", "plan"]):
            intent = "menu_planning"

        elif any(word in lower for word in ["send", "message"]):
            intent = "messaging"

        elif any(word in lower for word in ["find", "look up", "search"]):
            intent = "record_lookup"

        else:
            intent = "general"

        # Detect sentiment
        positive_words = [
            "love", "excellent", "great",
            "good", "delicious", "tasty",
        ]

        negative_words = [
            "bad", "poor", "hate",
            "terrible", "worst",
        ]

        has_positive = any(word in lower for word in positive_words)
        has_negative = any(word in lower for word in negative_words)

        if has_positive and has_negative:
            sentiment = "mixed"
        elif has_positive:
            sentiment = "positive"
        elif has_negative:
            sentiment = "negative"
        else:
            sentiment = "unknown"

        # Detect rating
        match = re.search(
            r"\b([1-5])\s*(?:/5|stars?|rating)\b",
            lower,
        )

        rating = int(match.group(1)) if match else None

        # Detect food item
        food_items = [
            "paneer", "rice", "dosa", "idli",
            "chapati", "roti", "chicken",
            "biryani", "dal", "sambar",
            "curd", "vegetables",
        ]

        food_item = next(
            (item.title() for item in food_items if item in lower),
            None,
        )

        requires_tool = intent in {
            "menu_lookup",
            "menu_planning",
            "record_lookup",
            "messaging",
        }

        return self.schema(
            intent=intent,
            sentiment=sentiment,
            food_item=food_item,
            rating=rating,
            requires_tool=requires_tool,
            response="I can help with your food menu and feedback request.",
        )


class OfflineLLM:
    """Rule-based stand-in for the Food Menu Agent."""

    def bind_tools(self, _tools):
        return self

    def with_structured_output(self, schema, **kwargs):
        """Provide rule-based Pydantic structured output."""
        return OfflineStructuredLLM(schema)

    def invoke(self, messages: list[BaseMessage]) -> AIMessage:

        last = messages[-1]

        # -------------------------------------------------
        # HANDLE DATABASE TOOL RESULTS
        # -------------------------------------------------

        if isinstance(last, ToolMessage):
            return AIMessage(
                content=f"Here is what I found:\n{last.content}"
            )

        text = last.content if isinstance(last, HumanMessage) else ""
        text = text if isinstance(text, str) else str(text)

        lower = text.lower().strip()
        today = date.today()

        # -------------------------------------------------
        # 1. EXTRACT DATE
        # -------------------------------------------------

        requested_date = ""

        date_match = re.search(r"\d{4}-\d{2}-\d{2}", text)

        if date_match:
            requested_date = date_match.group()

        elif "tomorrow" in lower:
            requested_date = (
                today + timedelta(days=1)
            ).isoformat()

        elif "yesterday" in lower:
            requested_date = (
                today - timedelta(days=1)
            ).isoformat()

        elif "today" in lower:
            requested_date = today.isoformat()

        # -------------------------------------------------
        # 2. EXTRACT MEAL TYPE
        # -------------------------------------------------

        meal_type = ""

        for meal in ["breakfast", "lunch", "dinner"]:
            if re.search(r"\b" + meal + r"\b", lower):
                meal_type = meal.title()
                break

        # -------------------------------------------------
        # 3. SUBMIT FEEDBACK
        # -------------------------------------------------

        submit_request = bool(
            re.search(
                r"\b(?:submit|add|give|record)\s+(?:my\s+)?feedback\b",
                lower,
            )
        )

        if submit_request:

            resident = re.search(r"\bR\d+\b", text, re.I)

            rating_match = re.search(
                r"\brating\s*[:=]?\s*([1-5])\b",
                text,
                re.I,
            )

            meal_match = re.search(
                r"\b(breakfast|lunch|dinner)\b",
                text,
                re.I,
            )

            comment_match = re.search(
                r"\bcomment\s*[:=]\s*(.+?)\s*$",
                text,
                re.I | re.S,
            )

            comment = (
                comment_match.group(1).strip()
                if comment_match
                else ""
            )

            if not all([
                resident,
                rating_match,
                meal_match,
                comment,
            ]):

                return AIMessage(
                    content=(
                        "I can help you submit your food feedback.\n\n"
                        "Please provide all four details:\n"
                        "1. Resident ID (example: R0019)\n"
                        "2. Meal type (Breakfast, Lunch or Dinner)\n"
                        "3. Rating (1 to 5)\n"
                        "4. Feedback comment\n\n"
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
                        requested_date or today.isoformat()
                    ),
                },
            )

        # -------------------------------------------------
        # 4. SEND MESSAGE
        # -------------------------------------------------

        send_request = re.search(
            r"^(?:please\s+)?send\s+(?:a\s+)?message\s+"
            r"to\s+(.+?)\s+"
            r"(?:about|saying|that)\s+(.+)$",
            text,
            re.I,
        )

        short_send_request = re.search(
            r"^(?:please\s+)?send\s+([^:]+?)\s*:\s*(.+)$",
            text,
            re.I,
        )

        if send_request or short_send_request:

            if send_request:
                recipient = send_request.group(1).strip()
                message_text = send_request.group(2).strip()

            else:
                recipient = short_send_request.group(1).strip()
                message_text = short_send_request.group(2).strip()

            return _call(
                "send_message",
                {
                    "to": recipient,
                    "text": message_text,
                },
            )

        # -------------------------------------------------
        # 5. TOP PREFERRED FOODS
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
        # 6. LOWEST-RATED MEALS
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
        # 7. MENU IMPROVEMENT RECOMMENDATIONS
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
        # 8. VEGETARIAN / NON-VEGETARIAN SEARCH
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
        # 9. FOOD SEARCH BY NAME
        # -------------------------------------------------

        food_search = re.search(
            r"^(?:please\s+)?"
            r"(?:search|find|show|look for|list)"
            r"\s+(?:me\s+)?"
            r"(?:(?:food|foods)\s+)?"
            r"(?:(?:food|foods)\s+)?"
            r"(?:items?\s+)?"
            r"(?:named|called|for)\s+(.+)$",
            text,
            re.I,
        )

        if food_search:

            query = food_search.group(1).strip(" .?!")

            if query:

                return _call(
                    "lookup_menu",
                    {
                        "food_name": query,
                        "limit": 21,
                    },
                )

        # -------------------------------------------------
        # 10. DIRECT FOOD SEARCH
        # -------------------------------------------------

        direct_food = re.search(
            r"^(?:please\s+)?"
            r"(?:do you have|is there|find(?: me)?|"
            r"search(?: for)?|look for|show(?: me)?|list)"
            r"\s+(.+)$",
            text,
            re.I,
        )

        if direct_food:

            query = direct_food.group(1).strip(" .?!")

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

            if query and not any(
                term in query.lower()
                for term in excluded_terms
            ):

                return _call(
                    "lookup_menu",
                    {
                        "food_name": query,
                        "limit": 21,
                    },
                )

        # -------------------------------------------------
        # 11. FEEDBACK ANALYSIS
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
        # 12. WEEKLY MENU GENERATION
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
        # 13. TENANT FEEDBACK LOOKUP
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
                        requested_date or today.isoformat()
                    ),
                    "meal_type": meal_type,
                    "limit": 10,
                },
            )

        # -------------------------------------------------
        # 14. TODAY'S OR DAILY FOOD MENU
        # -------------------------------------------------

        menu_request = any(
            word in lower
            for word in [
                "menu",
                "food schedule",
                "what food",
                "what are we eating",
            ]
        )

        if menu_request:

            return _call(
                "lookup_menu",
                {
                    "menu_date": (
                        requested_date or today.isoformat()
                    ),
                    "meal_type": meal_type,
                    "limit": 21,
                },
            )

        # -------------------------------------------------
        # 15. GENERIC RECORD LOOKUP
        # -------------------------------------------------

        found = re.search(
            r"(?:find|look ?up)\s+(.+)",
            text,
            re.I,
        )

        if found:

            return _call(
                "lookup_record",
                {
                    "query": found.group(1).strip(" .?!")
                },
            )

        # -------------------------------------------------
        # 16. GENERAL FOOD CONVERSATION
        # -------------------------------------------------

        positive_food_words = [
            "tasty",
            "delicious",
            "yummy",
            "great food",
            "good food",
            "enjoyed the food",
        ]

        if any(word in lower for word in positive_food_words):

            return AIMessage(
                content=(
                    "That's great to hear! I'm glad you enjoyed "
                    "your meal.\n\n"
                    "If you want to submit this as official feedback, "
                    "please provide your Resident ID, meal type, "
                    "rating and comment."
                )
            )

        negative_food_words = [
            "bad food",
            "not tasty",
            "too salty",
            "too spicy",
            "cold food",
            "poor quality",
        ]

        if any(word in lower for word in negative_food_words):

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
            "good evening",
        ]:

            return AIMessage(
                content=(
                    "Hello! Welcome to the PG Food Menu Assistant. "
                    "I can help you check daily menus, search food, "
                    "retrieve tenant feedback and analyze food ratings."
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
                "11. Submit feedback (requires approval).\n"
                "12. Send a message (requires approval)."
            )
        )


def _call(name: str, args: dict) -> AIMessage:
    """Create a tool-call AI message."""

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


class FallbackLLM:
    """Uses Groq first and switches to OfflineLLM if Groq fails."""

    def __init__(self, primary, fallback):
        self.primary = primary
        self.fallback = fallback

    def bind_tools(self, tools):

        if self.primary is not None:
            self.primary = self.primary.bind_tools(tools)

        self.fallback = self.fallback.bind_tools(tools)

        return self

    def with_structured_output(self, schema, **kwargs):
        """Enable structured output with Groq and offline fallback."""

        primary = None

        if self.primary is not None:
            primary = self.primary.with_structured_output(
                schema,
                **kwargs,
            )

        fallback = self.fallback.with_structured_output(
            schema,
            **kwargs,
        )

        return FallbackLLM(
            primary=primary,
            fallback=fallback,
        )

    def invoke(self, messages):

        if self.primary is not None:

            try:
                return self.primary.invoke(messages)

            except Exception as e:

                print(f"\nGroq request failed: {e}")

                print(
                    "Switching to OfflineLLM for the remaining session."
                )

                self.primary = None

        return self.fallback.invoke(messages)


def get_llm():
    """Initialize Groq with automatic OfflineLLM fallback."""

    model = os.getenv("LLM_MODEL", "").strip()

    if not model:

        print("Using OfflineLLM.")

        return OfflineLLM()

    try:

        from langchain.chat_models import init_chat_model

        llm = init_chat_model(
            model,
            temperature=0,
        )

        print(f"Groq configured: {model}")
        print("Offline fallback enabled.")

        return FallbackLLM(
            primary=llm,
            fallback=OfflineLLM(),
        )

    except Exception as e:

        print(f"Groq initialization failed: {e}")
        print("Switching to OfflineLLM.")

        return OfflineLLM()


def get_structured_llm(schema):
    """Return an LLM configured for Pydantic structured output."""

    model = get_llm()
    return model.with_structured_output(schema)
