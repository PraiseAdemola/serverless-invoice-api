"""Tiny structured (JSON) logger — one line per event, easy to query in CloudWatch Logs Insights."""

import json
import sys
import time

_context = {}


def bind(**fields):
    _context.clear()
    _context.update({k: v for k, v in fields.items() if v is not None})


def log(level, message, **fields):
    record = {"ts": round(time.time(), 3), "level": level, "message": message, **_context, **fields}
    print(json.dumps(record, default=str), file=sys.stdout, flush=True)


def info(message, **fields):
    log("INFO", message, **fields)


def error(message, **fields):
    log("ERROR", message, **fields)
