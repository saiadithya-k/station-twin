"""Structured logging: one JSON object per line. LOG_LEVEL and LOG_FORMAT=text change it."""

from __future__ import annotations

import json
import logging
import os

STANDARD = set(vars(logging.makeLogRecord({}))) | {"message", "asctime"}


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        row = dict(
            time=self.formatTime(record, "%Y-%m-%dT%H:%M:%S"),
            level=record.levelname,
            logger=record.name,
            message=record.getMessage(),
        )
        row |= {k: v for k, v in vars(record).items() if k not in STANDARD}
        if record.exc_info:
            row["error"] = self.formatException(record.exc_info)
        return json.dumps(row, default=str)


def setup_logging() -> None:
    root = logging.getLogger("stationtwin")
    if root.handlers:
        return
    h = logging.StreamHandler()
    h.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)s %(message)s")
        if os.environ.get("LOG_FORMAT") == "text"
        else JsonFormatter()
    )
    root.addHandler(h)
    root.setLevel(os.environ.get("LOG_LEVEL", "INFO"))
