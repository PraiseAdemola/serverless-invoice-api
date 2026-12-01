import boto3
import pytest
from moto import mock_aws

REGION = "eu-west-1"


class FakeStepFunctions:
    def __init__(self):
        self.started, self.decisions = [], []

    def start_execution(self, **kwargs):
        self.started.append(kwargs)
        return {"executionArn": f"arn:aws:states:{REGION}:123456789012:execution:sm:{kwargs['name']}"}

    def send_task_success(self, **kwargs):
        self.decisions.append(kwargs)
        return {}


@pytest.fixture(autouse=True)
def env(monkeypatch):
    for key, value in {
        "AWS_ACCESS_KEY_ID": "testing",
        "AWS_SECRET_ACCESS_KEY": "testing",
        "AWS_DEFAULT_REGION": REGION,
        "TABLE_NAME": "invoices-test",
        "STATE_MACHINE_ARN": f"arn:aws:states:{REGION}:123456789012:stateMachine:sm",
    }.items():
        monkeypatch.setenv(key, value)
    monkeypatch.delenv("FAULT_ERROR_RATE", raising=False)
    monkeypatch.delenv("FAULT_LATENCY_MS", raising=False)


@pytest.fixture
def table():
    from invoices import db

    db.table.cache_clear()
    with mock_aws():
        ddb = boto3.resource("dynamodb", region_name=REGION)
        tbl = ddb.create_table(
            TableName="invoices-test",
            KeySchema=[{"AttributeName": "invoice_id", "KeyType": "HASH"}],
            AttributeDefinitions=[{"AttributeName": "invoice_id", "AttributeType": "S"}],
            BillingMode="PAY_PER_REQUEST",
        )
        yield tbl
        db.table.cache_clear()


@pytest.fixture
def sfn(monkeypatch):
    from invoices import app

    fake = FakeStepFunctions()
    monkeypatch.setattr(app, "sfn_client", lambda: fake)
    return fake
