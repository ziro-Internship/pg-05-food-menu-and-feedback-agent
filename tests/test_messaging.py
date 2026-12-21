
from app.tools.messaging import send_message


def test_send_message_demo():
    result = send_message.invoke({
        "to": "Ravi",
        "text": "Tomorrow's menu is ready."
    })

    assert "(demo)" in result
    assert "Ravi" in result


def test_send_message_rejects_empty_values():
    result = send_message.invoke({"to": "", "text": "Hello"})
    assert "Error" in result
