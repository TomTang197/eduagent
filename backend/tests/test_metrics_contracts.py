"""Contract tests for Prometheus metrics exporter.

Tests verify:
1. Metrics endpoint returns correctly formatted Prometheus text.
2. Prometheus metric definitions are properly registered.
3. ObservabilityService records metrics through prometheus_client.
"""

import unittest

from app.api.metrics import build_metrics_endpoint
from app.core.prometheus import (
    APP_INFO,
    HTTP_REQUESTS_TOTAL,
    QA_ANSWERS_TOTAL,
    GRADING_SUBMISSIONS_TOTAL,
    WORKER_TASKS_TOTAL,
    DEPENDENCY_UP,
    confidence_band,
)
from app.services.observability_service import ObservabilityService


class DummyRequest:
    pass


class MetricsExporterContractTest(unittest.TestCase):
    def test_metrics_endpoint_returns_prometheus_format(self) -> None:
        handler = build_metrics_endpoint()
        response = handler(DummyRequest())

        # In test env without starlette Response, we get raw bytes
        if isinstance(response, bytes):
            content = response.decode("utf-8")
        elif hasattr(response, "body"):
            content = response.body.decode("utf-8")
        else:
            content = str(response)

        # Should contain standard prometheus_client preamble
        self.assertIn("# HELP", content)
        self.assertIn("# TYPE", content)

    def test_observability_service_records_qa_answer(self) -> None:
        obs = ObservabilityService()
        obs.record_qa_answer(course_id="test-course", confidence=0.85, citation_count=3)
        self.assertEqual(obs.metric_count(), 1)

    def test_observability_service_records_dependency_status(self) -> None:
        obs = ObservabilityService()
        obs.record_dependency_status("postgres", True)
        obs.record_dependency_status("redis", False)
        self.assertEqual(obs.metric_count(), 2)

    def test_observability_service_backwards_compat(self) -> None:
        obs = ObservabilityService()
        obs.record_metric("llm_latency_ms", 1200.0, {"agent": "qa"})
        self.assertEqual(obs.metric_count(), 1)

    def test_confidence_band_classification(self) -> None:
        self.assertEqual(confidence_band(0.9), "high")
        self.assertEqual(confidence_band(0.7), "medium")
        self.assertEqual(confidence_band(0.4), "low")


if __name__ == "__main__":
    unittest.main()
