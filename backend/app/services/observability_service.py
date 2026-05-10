"""Observability service backed by Prometheus metrics.

Provides a high-level interface for recording custom application metrics.
Uses the metric definitions from ``app.core.prometheus`` under the hood.
"""

from __future__ import annotations

from typing import Any

import structlog

from app.core.prometheus import (
    DEPENDENCY_UP,
    QA_ANSWERS_TOTAL,
    GRADING_SUBMISSIONS_TOTAL,
    RAG_CITATION_COUNT,
    RAG_RETRIEVAL_DURATION_SECONDS,
    confidence_band,
)

logger = structlog.get_logger()


class ObservabilityService:
    """Application-level observability facade.

    Wraps prometheus_client metrics and structlog to provide a
    convenient API for services and agents.
    """

    def __init__(self) -> None:
        self._metric_count = 0

    def record_qa_answer(self, course_id: str, confidence: float, citation_count: int) -> None:
        """Record a QA answer event with Prometheus metrics."""
        band = confidence_band(confidence)
        QA_ANSWERS_TOTAL.labels(course_id=course_id, confidence_band=band).inc()
        RAG_CITATION_COUNT.observe(citation_count)
        self._metric_count += 1
        logger.info(
            "qa.answer",
            course_id=course_id,
            confidence=confidence,
            confidence_band=band,
            citation_count=citation_count,
        )

    def record_grading(self) -> None:
        """Record a grading submission event."""
        GRADING_SUBMISSIONS_TOTAL.inc()
        self._metric_count += 1

    def record_retrieval_duration(self, duration_seconds: float) -> None:
        """Record RAG retrieval latency."""
        RAG_RETRIEVAL_DURATION_SECONDS.observe(duration_seconds)
        self._metric_count += 1

    def record_dependency_status(self, name: str, is_up: bool) -> None:
        """Report whether a named dependency is reachable."""
        DEPENDENCY_UP.labels(dependency=name).set(1.0 if is_up else 0.0)
        self._metric_count += 1

    def start_trace(self, request_id: str, actor_id: str) -> dict[str, Any]:
        """Return a trace context dict for the current request."""
        return {
            "request_id": request_id,
            "actor_id": actor_id,
            "spans": ["api", "agent", "retriever", "llm"],
        }

    def record_metric(self, name: str, value: float, labels: dict[str, str]) -> None:
        """Generic metric recording (backwards compatible)."""
        self._metric_count += 1
        logger.debug("metric.recorded", name=name, value=value, labels=labels)

    def metric_count(self) -> int:
        return self._metric_count
