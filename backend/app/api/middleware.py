"""FastAPI middleware for request tracing, audit logging, and metrics.

RequestIDMiddleware: Generates a unique request ID for every inbound request
and attaches it to the response as X-Request-ID.

AuditMiddleware: Logs every mutating request (POST/PUT/PATCH/DELETE) to the
AuditService for compliance and debugging purposes.

PrometheusMiddleware: Records HTTP request count and latency histograms
for every request using prometheus_client.
"""

from __future__ import annotations

import time
from typing import Callable
from uuid import uuid4

try:
    from starlette.middleware.base import BaseHTTPMiddleware
    from starlette.requests import Request
    from starlette.responses import Response
except ImportError:  # pragma: no cover – lightweight test environments
    BaseHTTPMiddleware = object  # type: ignore[assignment, misc]
    Request = object  # type: ignore[assignment, misc]
    Response = object  # type: ignore[assignment, misc]

from app.core.prometheus import HTTP_REQUEST_DURATION_SECONDS, HTTP_REQUESTS_TOTAL
from app.services.audit_service import AuditService


class RequestIDMiddleware(BaseHTTPMiddleware):  # type: ignore[misc]
    """Injects X-Request-ID into every request/response cycle."""

    async def dispatch(self, request: Request, call_next: Callable[..., object]) -> Response:  # type: ignore[override]
        request_id = request.headers.get("X-Request-ID") or f"req-{uuid4().hex[:16]}"
        request.state.request_id = request_id  # type: ignore[union-attr]
        response: Response = await call_next(request)  # type: ignore[misc]
        response.headers["X-Request-ID"] = request_id  # type: ignore[union-attr]
        return response


class AuditMiddleware(BaseHTTPMiddleware):  # type: ignore[misc]
    """Records an audit event for every mutating HTTP request."""

    _MUTATING_METHODS = {"POST", "PUT", "PATCH", "DELETE"}
    _SKIP_PATHS = {"/health", "/docs", "/openapi.json", "/redoc"}

    def __init__(self, app: object, audit_service: AuditService) -> None:
        super().__init__(app)  # type: ignore[arg-type]
        self._audit_service = audit_service

    async def dispatch(self, request: Request, call_next: Callable[..., object]) -> Response:  # type: ignore[override]
        start = time.monotonic()
        response: Response = await call_next(request)  # type: ignore[misc]
        elapsed_ms = round((time.monotonic() - start) * 1000, 1)

        if (
            request.method in self._MUTATING_METHODS  # type: ignore[union-attr]
            and request.url.path not in self._SKIP_PATHS  # type: ignore[union-attr]
        ):
            actor_id = getattr(getattr(request, "state", None), "user_id", "anonymous")
            request_id = getattr(getattr(request, "state", None), "request_id", "unknown")
            self._audit_service.record(
                actor_id=actor_id,
                action=f"{request.method} {request.url.path}",  # type: ignore[union-attr]
                resource_type="http_request",
                resource_id=request_id,
                metadata={
                    "status_code": response.status_code,  # type: ignore[union-attr]
                    "elapsed_ms": elapsed_ms,
                },
            )

        return response


class PrometheusMiddleware(BaseHTTPMiddleware):  # type: ignore[misc]
    """Instruments every HTTP request with Prometheus counters and histograms."""

    _SKIP_PATHS = {"/metrics", "/health", "/docs", "/openapi.json", "/redoc"}

    async def dispatch(self, request: Request, call_next: Callable[..., object]) -> Response:  # type: ignore[override]
        path = getattr(getattr(request, "url", None), "path", "/unknown")
        method = getattr(request, "method", "GET")

        if path in self._SKIP_PATHS:
            return await call_next(request)  # type: ignore[misc, return-value]

        start = time.perf_counter()
        response: Response = await call_next(request)  # type: ignore[misc]
        duration = time.perf_counter() - start

        status = str(getattr(response, "status_code", 0))
        HTTP_REQUESTS_TOTAL.labels(method=method, path=path, status_code=status).inc()
        HTTP_REQUEST_DURATION_SECONDS.labels(method=method, path=path).observe(duration)

        return response

