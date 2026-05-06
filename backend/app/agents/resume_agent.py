from __future__ import annotations

from app.domain.models import ResumeDimension, ResumeReviewResult, ResumeSuggestion


class ResumeAgent:
    DIMENSIONS = [
        "work_experience",
        "skill_match",
        "project_description",
        "quantified_impact",
        "format_structure",
        "expression_quality",
    ]

    def review_resume(self, resume_id: str, text: str, target_role: str) -> ResumeReviewResult:
        has_numbers = any(character.isdigit() for character in text)
        dimensions = [
            ResumeDimension(name=name, score=self._score_dimension(name, text, has_numbers), evidence=text[:120])
            for name in self.DIMENSIONS
        ]
        suggestions = [
            ResumeSuggestion(
                priority="high" if not has_numbers else "medium",
                source_excerpt=text[:120],
                recommendation=(
                    "Add measurable outcomes for the target role."
                    if not has_numbers
                    else "Connect quantified outcomes more directly to business or learning impact."
                ),
            )
        ]
        return ResumeReviewResult(
            resume_id=resume_id,
            target_role=target_role,
            dimensions=dimensions,
            suggestions=suggestions,
        )

    def _score_dimension(self, name: str, text: str, has_numbers: bool) -> float:
        base_score = 0.65 if len(text.split()) >= 6 else 0.45
        if name == "quantified_impact" and has_numbers:
            return 0.85
        return base_score
