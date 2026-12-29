"""JSON logs to stderr, so audit events and errors can be shipped as-is."""

from __future__ import annotations

import json
import logging
import sys
from datetime import UTC, datetime


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        msg = record.getMessage()
        try:
            payload = json.loads(msg) if msg.startswith("{") else {"message": msg}
        except json.JSONDecodeError:
            payload = {"message": msg}
        base = {"ts": datetime.now(UTC).isoformat(), "level": record.levelname, "logger": record.name}
        if record.exc_info:
            base["error"] = self.formatException(record.exc_info)
        return json.dumps({**base, **payload}, default=str)


def configure(level: str = "INFO") -> None:
    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(JsonFormatter())
    root = logging.getLogger()
    root.handlers[:] = [handler]
    root.setLevel(level)
