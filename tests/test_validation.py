from decimal import Decimal

from invoices.validation import validate_new_invoice


def test_valid_invoice_is_cleaned():
    clean, errors = validate_new_invoice({"customer_name": " Acme ", "amount": 250.5, "currency": "NGN"})
    assert errors == []
    assert clean["customer_name"] == "Acme"
    assert clean["amount"] == Decimal("250.50")


def test_missing_fields_are_reported():
    _, errors = validate_new_invoice({})
    assert "customer_name is required." in errors
    assert "amount must be a number." in errors


def test_bad_values_are_rejected():
    _, errors = validate_new_invoice(
        {"customer_name": "Acme", "amount": -5, "currency": "naira", "due_date": "next week"}
    )
    assert len(errors) == 3


def test_booleans_are_not_amounts():
    _, errors = validate_new_invoice({"customer_name": "Acme", "amount": True})
    assert "amount must be a number." in errors
