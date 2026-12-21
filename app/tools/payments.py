
"""Safe simulated payment tools."""

import json
from langchain_core.tools import tool


@tool
def check_payment_status(payment_id: str) -> str:
    """Check a sample payment status using its payment ID."""
    payment_id = payment_id.strip().upper()

    if not payment_id:
        return json.dumps({"error": "Payment ID is required."})

    demo_payments = {
        "PAY001": {
            "payment_id": "PAY001",
            "resident": "Ravi",
            "amount": 5000,
            "status": "paid",
            "mode": "demo",
        },
        "PAY002": {
            "payment_id": "PAY002",
            "resident": "Priya",
            "amount": 4500,
            "status": "pending",
            "mode": "demo",
        },
    }

    result = demo_payments.get(payment_id)

    if result is None:
        return json.dumps({
            "payment_id": payment_id,
            "status": "not_found",
            "mode": "demo",
        })

    return json.dumps(result)


@tool
def simulate_payment(resident: str, amount: float, purpose: str) -> str:
    """Create a simulated payment confirmation. No real money is transferred."""
    resident = resident.strip()
    purpose = purpose.strip()

    if not resident or not purpose:
        return json.dumps({"error": "Resident and purpose are required."})

    if amount <= 0:
        return json.dumps({"error": "Amount must be greater than zero."})

    return json.dumps({
        "resident": resident,
        "amount": round(amount, 2),
        "purpose": purpose,
        "status": "simulated",
        "message": "Demo only. No real payment was processed.",
    })
