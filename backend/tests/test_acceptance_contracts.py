import unittest

from app.agents.grading_agent import GradingAgent
from app.agents.interview_agent import InterviewAgent
from app.agents.pipeline import PipelineOrchestrator
from app.agents.qa_agent import QAAgent
from app.agents.resume_agent import ResumeAgent
from app.core.rbac import Permission, Role, RolePolicy
from app.evals.quality_metrics import QualityGate
from app.services.audit_service import AuditService
from app.services.file_access_service import FileAccessService
from app.services.knowledge_service import KnowledgeService


class AcceptanceContractTest(unittest.TestCase):
    def test_platform_contracts_cover_all_production_domains(self) -> None:
        policy = RolePolicy()
        self.assertTrue(policy.allows(Role.ADMIN, Permission.MANAGE_SYSTEM))
        self.assertTrue(policy.allows(Role.TEACHER, Permission.REVIEW_GRADING))
        self.assertFalse(policy.allows(Role.STUDENT, Permission.REVIEW_GRADING))

        audit_service = AuditService()
        event = audit_service.record(
            actor_id="teacher-1",
            action="grading.reviewed",
            resource_type="exam_submission",
            resource_id="submission-1",
        )
        self.assertEqual(event.action, "grading.reviewed")

        file_access = FileAccessService()
        signed_url = file_access.create_signed_url(
            file_id="resume-1",
            owner_id="student-1",
            requester_id="student-1",
            permission=Permission.READ_OWN_REPORTS,
        )
        self.assertIn("resume-1", signed_url)

        knowledge = KnowledgeService()
        document = knowledge.ingest_document(
            course_id="python-backend",
            title="FastAPI Dependency Injection",
            body="FastAPI dependencies can share request-scoped services.",
        )
        self.assertEqual(document.course_id, "python-backend")
        self.assertGreater(len(document.chunks), 0)

        qa_result = QAAgent(knowledge).answer(
            question="How does FastAPI dependency injection work?",
            course_id="python-backend",
            conversation_id="conversation-1",
        )
        self.assertGreaterEqual(qa_result.confidence, 0.5)
        self.assertGreater(len(qa_result.citations), 0)

        grading_result = GradingAgent().grade_submission(
            submission_id="submission-1",
            answers={"q1": "A", "q2": "Dependency injection shares services."},
            answer_key={"q1": "A"},
            rubric={"q2": "Mentions shared services"},
        )
        self.assertEqual(grading_result.status, "pending_teacher_review")
        self.assertGreaterEqual(grading_result.score, 1)

        resume_result = ResumeAgent().review_resume(
            resume_id="resume-1",
            text="Built a FastAPI service that reduced grading time by 40%.",
            target_role="Backend Developer",
        )
        self.assertEqual(len(resume_result.dimensions), 6)
        self.assertGreater(len(resume_result.suggestions), 0)

        interview_result = InterviewAgent().run_interview(
            interview_id="interview-1",
            resume_summary="FastAPI and PostgreSQL project experience",
            target_role="Backend Developer",
        )
        self.assertEqual(interview_result.final_state, "report")
        self.assertGreater(len(interview_result.questions), 0)

        pipeline_result = PipelineOrchestrator(
            resume_agent=ResumeAgent(),
            interview_agent=InterviewAgent(),
            qa_agent=QAAgent(knowledge),
            grading_agent=GradingAgent(),
        ).run(
            intent="Prepare me for a backend interview",
            payload={
                "resume_id": "resume-1",
                "resume_text": "Built FastAPI services with PostgreSQL.",
                "target_role": "Backend Developer",
            },
        )
        self.assertEqual(pipeline_result.status, "completed")
        self.assertGreaterEqual(len(pipeline_result.steps), 2)

        gate = QualityGate()
        decision = gate.evaluate(
            metrics={
                "rag_citation_coverage": 0.9,
                "grading_teacher_adjustment_rate": 0.1,
                "resume_actionable_suggestion_rate": 0.8,
                "interview_report_completion_rate": 0.95,
            }
        )
        self.assertTrue(decision.passed)


if __name__ == "__main__":
    unittest.main()
