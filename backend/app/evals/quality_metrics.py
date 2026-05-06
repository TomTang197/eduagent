from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class QualityDecision:
    passed: bool
    failures: list[str]


class QualityGate:
    THRESHOLDS = {
        "rag_citation_coverage": 0.8,
        "grading_teacher_adjustment_rate": 0.2,
        "resume_actionable_suggestion_rate": 0.75,
        "interview_report_completion_rate": 0.9,
    }

    def evaluate(self, metrics: dict[str, float]) -> QualityDecision:
        failures: list[str] = []
        for name, threshold in self.THRESHOLDS.items():
            value = metrics.get(name)
            if value is None:
                failures.append(f"Missing metric: {name}")
                continue
            if name.endswith("adjustment_rate"):
                if value > threshold:
                    failures.append(f"{name}={value} exceeds {threshold}")
            elif value < threshold:
                failures.append(f"{name}={value} is below {threshold}")
        return QualityDecision(passed=not failures, failures=failures)
