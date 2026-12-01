"""Input validation for invoices (standard library only, so the Lambda needs no extra packages)."""

import re
from datetime import date
from decimal import Decimal, InvalidOperation

CURRENCY = re.compile(r"^[A-Z]{3}$")
MAX_AMOUNT = Decimal("1000000000")


def _to_decimal(value):
    if isinstance(value, bool):
        return None
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        return None


def validate_new_invoice(payload):
    """Return (clean_invoice, errors)."""
    errors = []
    if not isinstance(payload, dict):
        return None, ["Body must be a JSON object."]

    customer = payload.get("customer_name")
    if not isinstance(customer, str) or not customer.strip():
        errors.append("customer_name is required.")
    elif len(customer) > 200:
        errors.append("customer_name must be 200 characters or fewer.")

    amount = _to_decimal(payload.get("amount"))
    if amount is None:
        errors.append("amount must be a number.")
    elif amount <= 0 or amount > MAX_AMOUNT:
        errors.append("amount must be greater than 0 and at most 1,000,000,000.")

    currency = payload.get("currency", "USD")
    if not isinstance(currency, str) or not CURRENCY.match(currency):
        errors.append("currency must be a 3-letter code such as USD or NGN.")

    due_date = payload.get("due_date")
    if due_date is not None:
        try:
            date.fromisoformat(due_date)
        except (TypeError, ValueError):
            errors.append("due_date must be YYYY-MM-DD.")

    description = payload.get("description", "")
    if not isinstance(description, str) or len(description) > 1000:
        errors.append("description must be text of 1000 characters or fewer.")

    if errors:
        return None, errors

    return {
        "customer_name": customer.strip(),
        "amount": amount.quantize(Decimal("0.01")),
        "currency": currency,
        "due_date": due_date,
        "description": description,
    }, []
