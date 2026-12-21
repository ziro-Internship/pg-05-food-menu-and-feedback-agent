
"""LLM configuration and structured output support (Day 8)."""

import os
import re
import uuid

from langchain_core.messages import (
    AIMessage,
    BaseMessage,
    HumanMessage,
    ToolMessage,
)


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

        # Detect rating between 1 and 5
        match = re.search(
            r"\b([1-5])\s*(?:/5|stars?|rating)\b",
            lower,
        )

        rating = int(match.group(1)) if match else None

        # Detect common food items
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

        # Decide whether a tool is required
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
    """Rule-based stand-in for an LLM."""

    def bind_tools(self, _tools):
        return self

    def with_structured_output(self, schema, **kwargs):
        return OfflineStructuredLLM(schema)

    def invoke(self, messages: list[BaseMessage]) -> AIMessage:
        last = messages[-1]

        if isinstance(last, ToolMessage):
            return AIMessage(
                content=f"Here is what I found: {last.content}"
            )

        text = last.content if isinstance(last, HumanMessage) else ""
        text = text if isinstance(text, str) else str(text)

        # Record lookup
        found = re.search(
            r"(?:find|look ?up|search)\s+(.+)",
            text,
            re.I,
        )

        if found:
            return _call(
                "lookup_record",
                {"query": found.group(1).strip(" .?!")},
            )

        # Message sending
        sent = re.search(
            r"(?:send|message)\s+(\w+)\s*[:,-]\s*(.+)",
            text,
            re.I,
        )

        if sent:
            return _call(
                "send_message",
                {
                    "to": sent.group(1),
                    "text": sent.group(2).strip(),
                },
            )

        return AIMessage(
            content=(
                "I can look up records ('find <name or city>') "
                "or send a message ('send <name>: <text>')."
            )
        )


def _call(name: str, args: dict) -> AIMessage:
    """Create a LangChain tool call."""

    return AIMessage(
        content="",
        tool_calls=[
            {
                "name": name,
                "args": args,
                "id": f"call_{uuid.uuid4().hex[:8]}",
            }
        ],
    )


def get_llm():
    """Return configured real LLM or offline fallback."""

    model = os.getenv("LLM_MODEL", "").strip()

    if not model:
        return OfflineLLM()

    from langchain.chat_models import init_chat_model

    return init_chat_model(model, temperature=0)


def get_structured_llm(schema):
    """Return an LLM configured for Pydantic structured output."""

    model = get_llm()
    return model.with_structured_output(schema)
