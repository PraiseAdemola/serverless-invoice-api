"""DynamoDB access for invoices."""

import os
import time
import uuid
from functools import lru_cache

import boto3
from boto3.dynamodb.conditions import Attr


@lru_cache(maxsize=1)
def table():
    return boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])


def now_iso():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def create_invoice(data):
    item = {
        **{k: v for k, v in data.items() if v is not None},
        "invoice_id": str(uuid.uuid4()),
        "status": "DRAFT",
        "created_at": now_iso(),
        "updated_at": now_iso(),
    }
    table().put_item(Item=item, ConditionExpression=Attr("invoice_id").not_exists())
    return item


def get_invoice(invoice_id):
    return table().get_item(Key={"invoice_id": invoice_id}).get("Item")


def list_invoices(limit=50, status=None):
    kwargs = {"Limit": limit}
    if status:
        kwargs["FilterExpression"] = Attr("status").eq(status)
    return table().scan(**kwargs).get("Items", [])


def transition(invoice_id, from_status, to_status, extra=None, remove=None):
    """Move an invoice between statuses only if it is currently in from_status."""
    sets = {"status": to_status, "updated_at": now_iso(), **(extra or {})}
    names = {f"#{k}": k for k in sets}
    values = {f":{k}": v for k, v in sets.items()}
    values[":from"] = from_status
    expr = "SET " + ", ".join(f"#{k} = :{k}" for k in sets)
    if remove:
        names.update({f"#{k}": k for k in remove})
        expr += " REMOVE " + ", ".join(f"#{k}" for k in remove)
    return table().update_item(
        Key={"invoice_id": invoice_id},
        UpdateExpression=expr,
        ConditionExpression="#status = :from",
        ExpressionAttributeNames=names,
        ExpressionAttributeValues=values,
        ReturnValues="ALL_NEW",
    )["Attributes"]


def set_fields(invoice_id, fields):
    names = {f"#{k}": k for k in fields}
    values = {f":{k}": v for k, v in fields.items()}
    table().update_item(
        Key={"invoice_id": invoice_id},
        UpdateExpression="SET " + ", ".join(f"#{k} = :{k}" for k in fields),
        ExpressionAttributeNames=names,
        ExpressionAttributeValues=values,
    )
