# API reference

Base URL: the `api_url` Terraform output. All bodies are JSON.
Send an optional `x-correlation-id` header to trace a request through the logs;
it is echoed back on every response.

## Invoice

| Field | Type | Notes |
| --- | --- | --- |
| `invoice_id` | string | UUID, set by the API |
| `customer_name` | string | Required, up to 200 characters |
| `amount` | number | Required, greater than 0, stored to 2 decimal places |
| `currency` | string | 3-letter code, default `USD` |
| `due_date` | string | Optional, `YYYY-MM-DD` |
| `description` | string | Optional, up to 1000 characters |
| `status` | string | `DRAFT`, `PENDING_APPROVAL`, `APPROVED` or `REJECTED` |
| `created_at`, `updated_at`, `decided_at` | string | ISO 8601 UTC |

## Endpoints

### `POST /invoices` → 201
```bash
curl -s -X POST "$API/invoices" -H 'Content-Type: application/json' \
  -d '{"customer_name":"Acme Ltd","amount":450,"currency":"NGN","due_date":"2026-12-31"}'
```
400 with an `errors` list if the body is invalid.

### `GET /invoices` → 200
Optional `?status=PENDING_APPROVAL`. Returns `{"items": [...], "count": n}`.

### `GET /invoices/{id}` → 200 | 404

### `POST /invoices/{id}/submit` → 202 | 404 | 409
Starts the approval workflow. Only `DRAFT` invoices can be submitted.

- Amount at or below the threshold (default 1000): approved automatically within seconds.
- Above the threshold: waits for a decision for up to 7 days, then expires as `REJECTED`.

### `POST /invoices/{id}/approve` and `/reject` → 202 | 404 | 409
Sends the decision to the waiting workflow. 409 if the invoice isn't waiting for one.

## Errors

| Status | Meaning |
| --- | --- |
| 400 | Invalid input — see `errors` |
| 404 | Invoice or route not found |
| 409 | Invoice is in the wrong status for that action |
| 429 | Throttled by API Gateway |
| 500 | Unexpected error — the response includes a `correlation_id` to search the logs for |
