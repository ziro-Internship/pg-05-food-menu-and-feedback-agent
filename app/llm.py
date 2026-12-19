
"""Offline and real LLM configuration for Food Menu & Feedback Agent."""

import os
import re
import uuid

from langchain_core.messages import (
    AIMessage,
    BaseMessage,
    HumanMessage,
    ToolMessage,
)


class OfflineLLM:
    """Rule-based LLM for testing without an API key."""

    def bind_tools(self, tools):
        return self

    def invoke(self, messages: list[BaseMessage]) -> AIMessage:
        last = messages[-1]

        # Respond after a tool has executed.
        if isinstance(last, ToolMessage):
            return AIMessage(
                content=f"Here is the result: {last.content}"
            )

        text = last.content if isinstance(last, HumanMessage) else ""
        text = str(text).strip()

        # 1. Get food menu
        menu_match = re.search(
            r"(?:menu|food menu).*?(\d{4}-\d{2}-\d{2})",
            text,
            re.I
        )

        if menu_match:
            meal_match = re.search(
                r"\b(breakfast|lunch|dinner)\b",
                text,
                re.I
            )

            return _call(
                "get_menu",
                {
                    "menu_date": menu_match.group(1),
                    "meal_type": meal_match.group(1) if meal_match else ""
                }
            )

        # 2. Submit food feedback
        feedback_match = re.search(
            r"(?:submit|give|add)\s+(?:my\s+)?feedback",
            text,
            re.I
        )

        if feedback_match:
            resident = re.search(
                r"resident(?:_id)?\s*[:=]?\s*(R\d+)",
                text,
                re.I
            )

            menu = re.search(
                r"(?:daily_menu_id|menu_id|menu)\s*[:=]?\s*(M\d+)",
                text,
                re.I
            )

            rating = re.search(
                r"rating\s*[:=]?\s*([1-5])",
                text,
                re.I
            )

            comment = re.search(
                r"comment\s*[:=]\s*(.+)",
                text,
                re.I
            )

            if resident and menu and rating and comment:
                return _call(
                    "submit_feedback",
                    {
                        "resident_id": resident.group(1).upper(),
                        "daily_menu_id": menu.group(1).upper(),
                        "rating": int(rating.group(1)),
                        "comment": comment.group(1).strip()
                    }
                )

            return AIMessage(
                content=(
                    "To submit feedback, provide resident ID, "
                    "menu ID, rating (1-5), and comment.\n"
                    "Example: submit feedback resident_id=R001 "
                    "menu_id=M0016 rating=5 "
                    "comment=Good food quality"
                )
            )

        # 3. Get feedback summary
        if re.search(
            r"(?:feedback\s+summary|summary\s+of\s+feedback|"
            r"average\s+rating|feedback\s+report)",
            text,
            re.I
        ):
            start = re.search(
                r"start(?:_date)?\s*[:=]?\s*(\d{4}-\d{2}-\d{2})",
                text,
                re.I
            )

            end = re.search(
                r"end(?:_date)?\s*[:=]?\s*(\d{4}-\d{2}-\d{2})",
                text,
                re.I
            )

            meal = re.search(
                r"\b(breakfast|lunch|dinner)\b",
                text,
                re.I
            )

            return _call(
                "get_feedback_summary",
                {
                    "start_date": start.group(1) if start else "",
                    "end_date": end.group(1) if end else "",
                    "meal_type": meal.group(1) if meal else ""
                }
            )

        # 4. Default response
        return AIMessage(
            content=(
                "Hello! I am your Food Menu and Feedback Assistant.\n\n"
                "I can help you with:\n"
                "1. View food menus.\n"
                "2. Submit food feedback.\n"
                "3. View feedback summaries.\n\n"
                "Examples:\n"
                "- Show menu for 2026-12-19\n"
                "- Show lunch menu for 2026-12-19\n"
                "- Submit feedback resident_id=R001 "
                "menu_id=M0016 rating=5 comment=Good food quality\n"
                "- Show feedback summary"
            )
        )


def _call(name: str, args: dict) -> AIMessage:
    return AIMessage(
        content="",
        tool_calls=[
            {
                "name": name,
                "args": args,
                "id": f"call_{uuid.uuid4().hex[:8]}"
            }
        ]
    )


def get_llm():
    model = os.getenv("LLM_MODEL", "").strip()

    if not model:
        return OfflineLLM()

    from langchain.chat_models import init_chat_model

    return init_chat_model(model, temperature=0)
