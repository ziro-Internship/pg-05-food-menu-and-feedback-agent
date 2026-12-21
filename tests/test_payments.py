
import json

from app.tools.payments import check_payment_status, simulate_payment


def test_check_existing_payment():
    result = json.loads(
        check_payment_status.invoke({"payment_id": "PAY001"})
    )

    assert result["status"] == "paid"
    assert result["mode"] == "demo"


def test_check_unknown_payment():
    result = json.loads(
        check_payment_status.invoke({"payment_id": "UNKNOWN"})
    )

    assert result["status"] == "not_found"


def test_simulate_payment():
    result = json.loads(
        simulate_payment.invoke({
            "resident": "Ravi",
            "amount": 5000,
            "purpose": "Monthly PG rent"
        })
    )

    assert result["status"] == "simulated"
    assert result["amount"] == 5000
    assert "No real payment" in result["message"]


def test_simulate_payment_rejects_invalid_amount():
    result = json.loads(
        simulate_payment.invoke({
            "resident": "Ravi",
            "amount": 0,
            "purpose": "Rent"
        })
    )

    assert "error" in result
