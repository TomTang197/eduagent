from __future__ import annotations

from app.domain.models import GradingResult
from app.services.judge0_service import Judge0Service


class GradingAgent:
    def __init__(self, judge0_service: Judge0Service | None = None) -> None:
        self._judge0_service = judge0_service or Judge0Service()

    def grade_submission(
        self,
        submission_id: str,
        answers: dict[str, str],
        answer_key: dict[str, str],
        rubric: dict[str, str],
        code_tests: dict[str, str] | None = None,
    ) -> GradingResult:
        score = 0.0
        code_tests = code_tests or {}
        max_score = float(len(answer_key) + len(rubric) + len(code_tests))
        feedback: list[str] = []
        weak_points: list[str] = []

        for question_id, expected in answer_key.items():
            actual = answers.get(question_id, "")
            if actual.strip().lower() == expected.strip().lower():
                score += 1.0
                feedback.append(f"{question_id}: objective answer is correct.")
            else:
                feedback.append(f"{question_id}: objective answer needs teacher review.")
                weak_points.append(question_id)

        for question_id, criterion in rubric.items():
            actual = answers.get(question_id, "")
            criterion_terms = {term.lower() for term in criterion.split() if len(term) > 3}
            actual_terms = {term.lower().strip(".,") for term in actual.split()}
            if criterion_terms & actual_terms:
                score += 1.0
                feedback.append(f"{question_id}: subjective answer matches rubric evidence.")
            else:
                feedback.append(f"{question_id}: subjective answer requires manual attention.")
                weak_points.append(question_id)

        for question_id, expected_output in code_tests.items():
            execution = self._judge0_service.run(
                question_id=question_id,
                source_code=answers.get(question_id, ""),
                expected_output=expected_output,
            )
            if execution.passed:
                score += 1.0
                feedback.append(f"{question_id}: code execution passed expected output.")
            else:
                feedback.append(f"{question_id}: code execution failed expected output.")
                weak_points.append(question_id)

        return GradingResult(
            submission_id=submission_id,
            score=score,
            max_score=max_score,
            status="pending_teacher_review",
            feedback=feedback,
            weak_points=weak_points,
        )
