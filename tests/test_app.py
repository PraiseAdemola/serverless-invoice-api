from invoices import app
from tests.helpers import call

NEW = {"customer_name": "Acme Ltd", "amount": 1500, "currency": "USD"}


def test_create_and_get(table, sfn):
    status, created = call(app.lambda_handler, "POST /invoices", NEW)
    assert status == 201
    assert created["status"] == "DRAFT"

    status, fetched = call(app.lambda_handler, "GET /invoices/{id}", invoice_id=created["invoice_id"])
    assert status == 200
    assert fetched["amount"] == 1500


def test_create_rejects_bad_input(table, sfn):
    status, body = call(app.lambda_handler, "POST /invoices", {"amount": "lots"})
    assert status == 400
    assert body["errors"]


def test_list_filters_by_status(table, sfn):
    call(app.lambda_handler, "POST /invoices", NEW)
    status, body = call(app.lambda_handler, "GET /invoices", query={"status": "DRAFT"})
    assert status == 200
    assert body["count"] == 1


def test_unknown_invoice_is_404(table, sfn):
    status, _ = call(app.lambda_handler, "GET /invoices/{id}", invoice_id="nope")
    assert status == 404


def test_submit_starts_workflow_once(table, sfn):
    _, created = call(app.lambda_handler, "POST /invoices", NEW)
    invoice_id = created["invoice_id"]

    status, body = call(app.lambda_handler, "POST /invoices/{id}/submit", invoice_id=invoice_id)
    assert status == 202
    assert body["status"] == "PENDING_APPROVAL"
    assert len(sfn.started) == 1

    status, _ = call(app.lambda_handler, "POST /invoices/{id}/submit", invoice_id=invoice_id)
    assert status == 409
    assert len(sfn.started) == 1


def test_approve_requires_waiting_token(table, sfn):
    _, created = call(app.lambda_handler, "POST /invoices", NEW)
    status, _ = call(app.lambda_handler, "POST /invoices/{id}/approve", invoice_id=created["invoice_id"])
    assert status == 409


def test_approve_sends_task_success(table, sfn):
    from invoices import db

    _, created = call(app.lambda_handler, "POST /invoices", NEW)
    invoice_id = created["invoice_id"]
    call(app.lambda_handler, "POST /invoices/{id}/submit", invoice_id=invoice_id)
    db.set_fields(invoice_id, {"approval_token": "token-abc"})

    status, body = call(app.lambda_handler, "POST /invoices/{id}/approve", invoice_id=invoice_id)
    assert status == 202
    assert sfn.decisions[0]["taskToken"] == "token-abc"

    _, fetched = call(app.lambda_handler, "GET /invoices/{id}", invoice_id=invoice_id)
    assert "approval_token" not in fetched


def test_injected_fault_returns_500(table, sfn, monkeypatch):
    monkeypatch.setenv("FAULT_ERROR_RATE", "1")
    status, body = call(app.lambda_handler, "GET /invoices")
    assert status == 500
    assert body["correlation_id"] == "test-123"
