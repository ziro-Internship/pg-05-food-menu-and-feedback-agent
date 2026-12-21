
import json

from app.tools.calendar import list_events, schedule_event


def test_list_all_events():
    result = json.loads(list_events.invoke({}))

    assert len(result) >= 1


def test_filter_events_by_date():
    result = json.loads(
        list_events.invoke({"date": "2026-12-25"})
    )

    assert result
    assert all(event["date"] == "2026-12-25" for event in result)


def test_schedule_event_demo():
    result = json.loads(
        schedule_event.invoke({
            "title": "Food Meeting",
            "date": "2026-12-28",
            "event_type": "meeting"
        })
    )

    assert result["status"] == "simulated"
    assert result["title"] == "Food Meeting"


def test_schedule_event_requires_title():
    result = json.loads(
        schedule_event.invoke({
            "title": "",
            "date": "2026-12-28"
        })
    )

    assert "error" in result
