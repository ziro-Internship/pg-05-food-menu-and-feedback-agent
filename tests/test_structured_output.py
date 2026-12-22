
from langchain_core.messages import HumanMessage
import pytest
from pydantic import ValidationError

from app.llm import get_structured_llm
from app.schemas import FoodFeedbackAnalysis


@pytest.fixture(autouse=True)
def use_offline_llm(monkeypatch):
    """
    Use OfflineLLM for structured-output tests.

    This makes tests predictable and avoids depending
    on Groq API responses or network availability.
    """
    monkeypatch.setenv("LLM_MODEL", "")


def test_positive_food_feedback():
    model = get_structured_llm(FoodFeedbackAnalysis)

    result = model.invoke([
        HumanMessage(content="The food is excellent, 5 stars")
    ])

    assert result.intent == "food_feedback"
    assert result.sentiment == "positive"
    assert result.rating == 5
    assert result.requires_tool is False


def test_menu_lookup_intent():
    model = get_structured_llm(FoodFeedbackAnalysis)

    result = model.invoke([
        HumanMessage(content="Show today's menu")
    ])

    assert result.intent == "menu_lookup"
    assert result.requires_tool is True


def test_rating_validation():
    with pytest.raises(ValidationError):
        FoodFeedbackAnalysis(
            intent="food_feedback",
            sentiment="positive",
            food_item="Paneer",
            rating=6,
            requires_tool=False,
            response="Thanks!",
        )


def test_structured_output_contains_required_fields():
    model = get_structured_llm(FoodFeedbackAnalysis)

    result = model.invoke([
        HumanMessage(content="Hello")
    ])

    data = result.model_dump()

    assert "intent" in data
    assert "sentiment" in data
    assert "food_item" in data
    assert "rating" in data
    assert "requires_tool" in data
    assert "response" in data