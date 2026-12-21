
"""Structured response schemas for the Food Menu Agent."""

from typing import Literal, Optional

from pydantic import BaseModel, Field


class FoodFeedbackAnalysis(BaseModel):
    """Predictable analysis of a PG tenant's food feedback."""

    intent: Literal[
        "greeting",
        "menu_lookup",
        "food_feedback",
        "menu_planning",
        "record_lookup",
        "messaging",
        "general",
    ] = Field(description="The user's main intent")

    sentiment: Literal[
        "positive",
        "negative",
        "neutral",
        "mixed",
        "unknown",
    ] = Field(description="Sentiment expressed in the user's message")

    food_item: Optional[str] = Field(
        default=None,
        description="Food item mentioned by the user, if any",
    )

    rating: Optional[int] = Field(
        default=None,
        ge=1,
        le=5,
        description="Food rating from 1 to 5, if provided",
    )

    requires_tool: bool = Field(
        description="Whether the request requires an agent tool",
    )

    response: str = Field(
        description="A short, simple response to the user's message",
    )
