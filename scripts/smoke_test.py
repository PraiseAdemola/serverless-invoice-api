"""End-to-end check against a deployed API.

Usage: python scripts/smoke_test.py https://abc123.execute-api.eu-west-1.amazonaws.com
Exits non-zero if anything fails, so the pipeline stops before prod.
"""

import json
import sys
import time
import urllib.error
import urllib.request

BASE = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else None


def request(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(
        f"{BASE}{path}",
        data=data,
        method=method,
        headers={"Content-Type": "application/json", "x-correlation-id": "smoke-test"},
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.status, json.loads(resp.read() or "{}")
    except urllib.error.HTTPError as err:
        return err.code, json.loads(err.read() or "{}")


def check(label, condition, detail=""):
    print(f"{'PASS' if condition else 'FAIL'}  {label} {detail}")
    if not condition:
        sys.exit(1)


def main():
    if not BASE:
        sys.exit("Usage: smoke_test.py <api_url>")

    status, body = request("POST", "/invoices", {"amount": "not a number"})
    check("rejects invalid input", status == 400, f"({status})")

    new_invoice = {"customer_name": "Smoke Test Ltd", "amount": 25, "currency": "USD"}
    status, invoice = request("POST", "/invoices", new_invoice)
    check("creates an invoice", status == 201, f"({status})")
    invoice_id = invoice["invoice_id"]

    status, fetched = request("GET", f"/invoices/{invoice_id}")
    check("reads it back", status == 200 and fetched["status"] == "DRAFT", f"({status})")

    status, _ = request("POST", f"/invoices/{invoice_id}/submit")
    check("submits it", status == 202, f"({status})")

    # Small invoices are auto-approved by the workflow within a few seconds.
    final = None
    for _ in range(20):
        time.sleep(1.5)
        _, fetched = request("GET", f"/invoices/{invoice_id}")
        final = fetched.get("status")
        if final in ("APPROVED", "REJECTED"):
            break
    check("workflow auto-approves a small invoice", final == "APPROVED", f"(status: {final})")

    print("Smoke test passed.")


if __name__ == "__main__":
    main()
