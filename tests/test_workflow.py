import pytest

from invoices import app, db
from tests.helpers import call
from workflow import steps


def _pending_invoice(sfn):
    _, created = call(app.lambda_handler, "POST /invoices", {"customer_name": "Acme", "amount": 50})
    call(app.lambda_handler, "POST /invoices/{id}/submit", invoice_id=created["invoice_id"])
    return created["invoice_id"]


def test_validate_returns_amount(table, sfn):
    invoice_id = _pending_invoice(sfn)
    out = steps.validate({"invoice_id": invoice_id}, None)
    assert out["amount"] == 50.0


def test_validate_rejects_draft(table, sfn):
    _, created = call(app.lambda_handler, "POST /invoices", {"customer_name": "Acme", "amount": 50})
    with pytest.raises(ValueError):
        steps.validate({"invoice_id": created["invoice_id"]}, None)


def test_token_then_finalize(table, sfn):
    invoice_id = _pending_invoice(sfn)
    steps.store_token({"invoice_id": invoice_id, "task_token": "tok"}, None)
    assert db.get_invoice(invoice_id)["approval_token"] == "tok"

    out = steps.finalize({"invoice_id": invoice_id, "decision": "APPROVED"}, None)
    assert out["status"] == "APPROVED"
    assert "approval_token" not in db.get_invoice(invoice_id)
