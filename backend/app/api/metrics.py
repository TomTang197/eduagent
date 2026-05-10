"""Prometheus metrics exporter.

Replaces the old stub with a real prometheus_client exposition endpoint.
The ``/metrics`` route returns metrics in the standard Prometheus text
format, suitable for scraping by a Prometheus server.
"""

from __future__ import annotations

from typing import Callable

try:
    from starlette.requests import Request
    from starlette.responses import Response
except ImportError:
    Request = object  # type: ignore
    Response = object  # type: ignore

from prometheus_client import (
    CONTENT_TYPE_LATEST,
    generate_latest,
)


def build_metrics_endpoint(observability: object = None) -> Callable[..., Response]:  # type: ignore[assignment]
    """Returns a handler for the /metrics endpoint in Prometheus format.

    The *observability* parameter is accepted for backwards compatibility
    with existing wiring in ``main.py`` but is no longer used — metrics
    are sourced directly from the ``prometheus_client`` global registry.
    """

    def metrics_handler(request: object) -> Response:  # type: ignore[override]
        body = generate_latest()
        if Response is object:  # lightweight test fallback
            return body  # type: ignore[return-value]
        return Response(  # type: ignore[call-arg]
            content=body,
            media_type=CONTENT_TYPE_LATEST,
        )

    return metrics_handler
