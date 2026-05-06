from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class MetricRecord:
    name: str
    value: float
    labels: dict[str, str]


class ObservabilityService:
    def __init__(self) -> None:
        self._metrics: list[MetricRecord] = []

    def start_trace(self, request_id: str, actor_id: str) -> dict[str, Any]:
        return {
            "request_id": request_id,
            "actor_id": actor_id,
            "spans": ["api", "agent", "retriever", "llm"],
        }

    def record_metric(self, name: str, value: float, labels: dict[str, str]) -> None:
        self._metrics.append(MetricRecord(name=name, value=value, labels=labels))

    def metric_count(self) -> int:
        return len(self._metrics)
