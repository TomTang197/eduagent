import unittest

from app.api.container import build_application_services
from app.api.handlers import EduAgentApi
from app.api.schemas import (
    GradingSubmissionRequest,
    InterviewStartRequest,
    KnowledgeDocumentRequest,
    LoginRequest,
    PipelineRunRequest,
    QuestionRequest,
    ResumeReviewRequest,
)


class ApiContractTest(unittest.TestCase):
    def test_api_handlers_expose_core_product_workflows(self) -> None:
        api = EduAgentApi(build_application_services())

        session = api.login(LoginRequest(email="admin@example.com", password="admin-secret"))
        self.assertEqual(session.role, "admin")
        self.assertIn("manage_system", session.permissions)

        answer = api.answer_question(
            QuestionRequest(
                question="How does FastAPI dependency injection work?",
                course_id="python-backend",
                conversation_id="conversation-api-1",
            )
        )
        self.assertGreaterEqual(answer.confidence, 0.5)
        self.assertGreater(len(answer.citations), 0)

        document = api.register_knowledge_document(
            KnowledgeDocumentRequest(
                course_id="python-backend",
                title="Redis Queue Operations",
                body="Redis queues buffer asynchronous grading tasks for worker processes.",
            )
        )
        self.assertEqual(document.course_id, "python-backend")
        self.assertEqual(document.title, "Redis Queue Operations")
        self.assertGreaterEqual(document.chunk_count, 1)

        refreshed_answer = api.answer_question(
            QuestionRequest(
                question="How do Redis queues support grading workers?",
                course_id="python-backend",
                conversation_id="conversation-api-knowledge-1",
            )
        )
        self.assertEqual(refreshed_answer.citations[0].title, "Redis Queue Operations")

        grading = api.grade_submission(
            GradingSubmissionRequest(
                submission_id="submission-api-1",
                answers={"q1": "A", "code1": "print('ok')"},
                answer_key={"q1": "A"},
                rubric={},
                code_tests={"code1": "ok"},
            )
        )
        self.assertEqual(grading.status, "pending_teacher_review")

        resume = api.review_resume(
            ResumeReviewRequest(
                resume_id="resume-api-1",
                text="Built a FastAPI service that reduced grading time by 40%.",
                target_role="Backend Developer",
            )
        )
        self.assertEqual(len(resume.dimensions), 6)

        interview = api.start_interview(
            InterviewStartRequest(
                student_id="student-api-1",
                target_role="Backend Developer",
                resume_summary="FastAPI and PostgreSQL project experience",
            )
        )
        self.assertEqual(interview.status, "started")
        self.assertTrue(interview.first_question)

        pipeline = api.run_pipeline(
            PipelineRunRequest(
                intent="Help me prepare for a backend interview",
                payload={
                    "resume_id": "resume-api-1",
                    "resume_text": "Built FastAPI services with PostgreSQL.",
                    "target_role": "Backend Developer",
                },
            )
        )
        self.assertEqual(pipeline.status, "completed")
        self.assertGreaterEqual(len(pipeline.steps), 2)

        paths = {route.path for route in api.route_manifest()}
        self.assertIn("/auth/login", paths)
        self.assertIn("/knowledge/documents", paths)
        self.assertIn("/qa/answer", paths)
        self.assertIn("/grading/submissions", paths)
        self.assertIn("/resumes/reviews", paths)
        self.assertIn("/interviews", paths)
        self.assertIn("/pipelines/run", paths)


if __name__ == "__main__":
    unittest.main()
