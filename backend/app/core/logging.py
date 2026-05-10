"""Structured logging configuration using structlog.

Call ``configure_logging()`` once at application startup (e.g. in main.py
or worker.py) to wire structlog processors for JSON output in production
and coloured human-readable output in development.

Usage in any module::

    import structlog
    logger = structlog.get_logger()
    logger.info("event.name", key="value")
"""

from __future__ import annotations

import logging
import sys

import structlog


def configure_logging(*, json_output: bool = False, log_level: str = "INFO") -> None:
    """Configure structlog and stdlib logging for the application.

    Args:
        json_output: When True, emit newline-delimited JSON.  When False
            (default / development), emit coloured key-value output.
        log_level: Root log level string (DEBUG, INFO, WARNING, ERROR).
    """

    shared_processors: list[structlog.types.Processor] = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_log_level,
        structlog.stdlib.add_logger_name,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.UnicodeDecoder(),
    ]

    if json_output:
        renderer: structlog.types.Processor = structlog.processors.JSONRenderer()
    else:
        renderer = structlog.dev.ConsoleRenderer()

    structlog.configure(
        processors=[
            *shared_processors,
            structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
        ],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )

    formatter = structlog.stdlib.ProcessorFormatter(
        processors=[
            structlog.stdlib.ProcessorFormatter.remove_processors_meta,
            renderer,
        ],
        foreign_pre_chain=shared_processors,
    )

    root = logging.getLogger()
    root.setLevel(getattr(logging, log_level.upper(), logging.INFO))

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)

    # Remove existing handlers to avoid duplicate output
    root.handlers.clear()
    root.addHandler(handler)

    # Silence noisy third-party loggers
    for noisy in ("uvicorn.access", "httpx", "httpcore"):
        logging.getLogger(noisy).setLevel(logging.WARNING)
