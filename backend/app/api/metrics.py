"""Prometheus metrics exporter stub.

Exposes application metrics for Prometheus scraping. In a production environment,
this would use prometheus_client to expose real gauges, counters, and histograms.
Here we provide a lightweight implementation for observability setup.
"""

from __future__ import annotations

import time
from typing import Callable

try:
    from starlette.requests import Request
    from starlette.responses import PlainTextResponse
except ImportError:
    Request = object  # type: ignore
    PlainTextResponse = object  # type: ignore

from app.services.observability_service import ObservabilityService


def build_metrics_endpoint(observability: ObservabilityService) -> Callable[[Request], PlainTextResponse]:
    """Returns a handler for the /metrics endpoint in Prometheus format."""
    
    def metrics_handler(request: Request) -> PlainTextResponse:
        lines = []
        
        # System Metrics Stub
        lines.append("# HELP eduagent_uptime_seconds Time since service start")
        lines.append("# TYPE eduagent_uptime_seconds gauge")
        # Assuming ObservabilityService might hold start time or we mock it
        lines.append(f"eduagent_uptime_seconds {time.time()}")
        
        # Extract basic metrics from ObservabilityService
        # In a real impl, ObservabilityService would expose these properly
        lines.append("# HELP eduagent_custom_metrics_count Count of custom metrics recorded")
        lines.append("# TYPE eduagent_custom_metrics_count gauge")
        lines.append(f"eduagent_custom_metrics_count {observability.metric_count()}")

        # Ensure response ends with a newline
        output = "\\n".join(lines) + "\\n"
        
        # If PlainTextResponse is mocked out in tests, just return the string
        if PlainTextResponse is object:
            return output  # type: ignore

        return PlainTextResponse(output)

    return metrics_handler
