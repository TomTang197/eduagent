"""Prometheus metrics for the EduAgent backend.

Exposes counters, histograms, and gauges that are scraped from ``/metrics``.
Metrics are registered globally and updated from middleware, services, and
route handlers.
"""

from __future__ import annotations

from prometheus_client import Counter, Histogram, Gauge, Info

# ── Application info ─────────────────────────────────────────────────────

APP_INFO = Info("eduagent", "EduAgent application metadata")

# ── HTTP request metrics ─────────────────────────────────────────────────

HTTP_REQUESTS_TOTAL = Counter(
    "eduagent_http_requests_total",
    "Total HTTP requests",
    labelnames=["method", "path", "status_code"],
)

HTTP_REQUEST_DURATION_SECONDS = Histogram(
    "eduagent_http_request_duration_seconds",
    "HTTP request duration in seconds",
    labelnames=["method", "path"],
    buckets=(0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0),
)

# ── Agent / pipeline metrics ────────────────────────────────────────────

QA_ANSWERS_TOTAL = Counter(
    "eduagent_qa_answers_total",
    "Total QA answers generated",
    labelnames=["course_id", "confidence_band"],
)

GRADING_SUBMISSIONS_TOTAL = Counter(
    "eduagent_grading_submissions_total",
    "Total grading submissions processed",
)

RAG_RETRIEVAL_DURATION_SECONDS = Histogram(
    "eduagent_rag_retrieval_duration_seconds",
    "RAG retrieval latency in seconds",
    buckets=(0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5),
)

RAG_CITATION_COUNT = Histogram(
    "eduagent_rag_citation_count",
    "Number of citations returned per QA answer",
    buckets=(0, 1, 2, 3, 5, 10),
)

# ── Worker / queue metrics ───────────────────────────────────────────────

WORKER_TASKS_TOTAL = Counter(
    "eduagent_worker_tasks_total",
    "Total worker tasks processed",
    labelnames=["task_name", "outcome"],
)

WORKER_TASK_DURATION_SECONDS = Histogram(
    "eduagent_worker_task_duration_seconds",
    "Worker task processing duration in seconds",
    labelnames=["task_name"],
    buckets=(0.1, 0.5, 1.0, 5.0, 10.0, 30.0, 60.0),
)

QUEUE_DEPTH = Gauge(
    "eduagent_queue_depth",
    "Current number of pending jobs in the task queue",
)

# ── Infrastructure health ───────────────────────────────────────────────

DEPENDENCY_UP = Gauge(
    "eduagent_dependency_up",
    "Whether a dependency is reachable (1=up, 0=down)",
    labelnames=["dependency"],
)


def confidence_band(confidence: float) -> str:
    """Bucket a confidence score into a label-safe band."""
    if confidence >= 0.8:
        return "high"
    if confidence >= 0.6:
        return "medium"
    return "low"
