from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PublishedGradingReport:
    submission_id: str
    teacher_id: str
    score: float
    feedback: list[str]
    status: str


class GradingReviewService:
    def confirm(
        self,
        submission_id: str,
        teacher_id: str,
        score: float,
        feedback: list[str],
    ) -> PublishedGradingReport:
        return PublishedGradingReport(
            submission_id=submission_id,
            teacher_id=teacher_id,
            score=score,
            feedback=feedback,
            status="published",
        )
