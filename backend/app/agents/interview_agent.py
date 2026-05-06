from __future__ import annotations

from app.domain.models import InterviewResult


class InterviewAgent:
    STATES = ["intro", "technical", "project", "report"]

    def run_interview(self, interview_id: str, resume_summary: str, target_role: str) -> InterviewResult:
        questions = [
            f"What makes you a strong fit for a {target_role} role?",
            "Explain a backend design decision from your strongest project.",
            "How would you debug a slow API endpoint in production?",
        ]
        scores = {
            "technical_depth": 0.76 if "FastAPI" in resume_summary else 0.62,
            "communication": 0.72,
            "project_reasoning": 0.74,
        }
        recommendations = [
            "Prepare a concise project architecture story.",
            "Practice explaining trade-offs with metrics and failure modes.",
        ]
        return InterviewResult(
            interview_id=interview_id,
            final_state=self.STATES[-1],
            questions=questions,
            scores=scores,
            recommendations=recommendations,
        )
