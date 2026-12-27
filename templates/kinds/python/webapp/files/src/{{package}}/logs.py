"""Logging for the whole process, set up once from the settings.

One handler on the root logger writes every line to standard output: this package's, the
web server's and the libraries'. Give the variable parts of a message as fields
(`logger.info("item added", extra={"item_id": item.id})`), and never log secrets or
personal data (see the observability skill).
"""

from __future__ import annotations

import json
import logging
import sys
from datetime import UTC, datetime

from {{package}}.settings import Settings

HANDLER = "{{package}}"
SERVER_LOGGERS = ("uvicorn", "uvicorn.error", "uvicorn.access")
# What every record has. Anything else was passed as `extra`; uvicorn adds a coloured copy
# of some messages, which is not wanted.
STANDARD_FIELDS = {*vars(logging.makeLogRecord({})), "message", "asctime", "color_message"}


class JsonFormatter(logging.Formatter):
    """One JSON object per line, so a line break in a value cannot forge an entry."""

    def format(self, record: logging.LogRecord) -> str:
        """Return the record as JSON; the standard fields win over `extra`."""
        extra = {key: value for key, value in vars(record).items() if key not in STANDARD_FIELDS}
        line: dict[str, object] = {
            **extra,
            "time": datetime.fromtimestamp(record.created, UTC).isoformat(),
            "level": record.levelname.lower(),
            "logger": record.name,
            "message": record.getMessage(),
        }
        if record.exc_info:
            line["exception"] = self.formatException(record.exc_info)
        return json.dumps(line, default=str)


def configure_logging(settings: Settings) -> None:
    """Apply the level and the format. Calling it again replaces the earlier setup."""
    handler = logging.StreamHandler(sys.stdout)
    handler.set_name(HANDLER)
    if settings.log_format == "json":
        handler.setFormatter(JsonFormatter())
    else:
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    root = logging.getLogger()
    root.handlers[:] = [item for item in root.handlers if item.get_name() != HANDLER]
    root.addHandler(handler)

    level = logging.getLevelNamesMapping()[settings.log_level.upper()]
    logging.getLogger("{{package}}").setLevel(level)
    # Libraries can write request headers and other private data at debug and info.
    root.setLevel(max(level, logging.WARNING))
    for name in SERVER_LOGGERS:
        logger = logging.getLogger(name)
        logger.setLevel(max(level, logging.INFO))
        if logger.handlers:  # none means it was turned off, as with --no-access-log
            logger.handlers.clear()
            logger.propagate = True
