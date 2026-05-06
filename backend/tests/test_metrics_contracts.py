"""Contract tests for Prometheus metrics exporter.

Tests verify:
1. Metrics endpoint returns correctly formatted Prometheus text.
2. ObservabilityService data is reflected in metrics output.
"""

import unittest

from app.api.metrics import build_metrics_endpoint
from app.services.observability_service import ObservabilityService


class DummyRequest:
    pass


class MetricsExporterContractTest(unittest.TestCase):
    def test_metrics_endpoint_output_format(self) -> None:
        obs = ObservabilityService()
        obs.record_metric("test_metric", 1.0, {})
        
        handler = build_metrics_endpoint(obs)
        response = handler(DummyRequest()) # type: ignore
        
        # When starlette is missing in test env, it returns a string
        if isinstance(response, str):
            content = response
        else:
            content = response.body.decode('utf-8')
            
        self.assertIn("eduagent_uptime_seconds", content)
        self.assertIn("eduagent_custom_metrics_count", content)
        # Should reflect 1 recorded metric
        self.assertIn("eduagent_custom_metrics_count 1", content)
        self.assertTrue(content.endswith("\\n"))


if __name__ == "__main__":
    unittest.main()
