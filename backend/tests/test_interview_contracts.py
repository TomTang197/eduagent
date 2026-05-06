import unittest

from app.services.interview_session_service import InterviewSessionService


class InterviewContractTest(unittest.TestCase):
    def test_interview_session_replays_turns_and_generates_report(self) -> None:
        service = InterviewSessionService()
        session = service.start(
            student_id="student-1",
            target_role="Backend Developer",
            resume_summary="FastAPI and PostgreSQL service experience",
        )

        first_question = service.next_question(session.session_id)
        service.answer(session.session_id, first_question, "I designed API boundaries and database indexes.")
        second_question = service.next_question(session.session_id)

        self.assertNotEqual(first_question, second_question)
        self.assertGreaterEqual(len(service.replay(session.session_id)), 1)

        report = service.complete(session.session_id)
        self.assertEqual(report.status, "completed")
        self.assertIn("technical_depth", report.scores)


if __name__ == "__main__":
    unittest.main()
