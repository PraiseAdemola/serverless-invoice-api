import json


def event(route, body=None, invoice_id=None, query=None):
    return {
        "routeKey": route,
        "body": json.dumps(body) if body is not None else None,
        "pathParameters": {"id": invoice_id} if invoice_id else None,
        "queryStringParameters": query,
        "headers": {"x-correlation-id": "test-123"},
        "requestContext": {"requestId": "req-1"},
    }


def call(handler, *args, **kwargs):
    response = handler(event(*args, **kwargs), None)
    return response["statusCode"], json.loads(response["body"])
