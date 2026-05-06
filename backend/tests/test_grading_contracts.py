import unittest

from app.agents.grading_agent import GradingAgent
from app.services.grading_review_service import GradingReviewService
from app.services.judge0_service import Judge0Service


class GradingContractTest(unittest.TestCase):
    def test_code_track_and_teacher_review_publish_report(self) -> None:
        judge0 = Judge0Service()
        agent = GradingAgent(judge0_service=judge0)

        result = agent.grade_submission(
            submission_id="submission-2",
            answers={"q1": "A", "code1": "print('ok')"},
            answer_key={"q1": "A"},
            rubric={},
            code_tests={"code1": "ok"},
        )

        self.assertEqual(result.status, "pending_teacher_review")
        self.assertIn("code1", " ".join(result.feedback))

        review_service = GradingReviewService()
        report = review_service.confirm(
            submission_id=result.submission_id,
            teacher_id="teacher-1",
            score=result.score,
            feedback=result.feedback,
        )

        self.assertEqual(report.status, "published")
        self.assertEqual(report.teacher_id, "teacher-1")


if __name__ == "__main__":
    unittest.main()
