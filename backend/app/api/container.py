from __future__ import annotations

from dataclasses import dataclass

from app.agents.grading_agent import GradingAgent
from app.agents.qa_agent import QAAgent
from app.agents.resume_agent import ResumeAgent
from app.core.rbac import Role
from app.domain.identity import User
from app.services.auth_service import AuthService
from app.services.interview_session_service import InterviewSessionService
from app.services.knowledge_gap_service import KnowledgeGapService
from app.services.knowledge_service import KnowledgeService
from app.services.pipeline_run_service import PipelineRunService


@dataclass(frozen=True)
class ApplicationServices:
    auth: AuthService
    knowledge: KnowledgeService
    qa_agent: QAAgent
    grading_agent: GradingAgent
    resume_agent: ResumeAgent
    interview_sessions: InterviewSessionService
    pipeline_runs: PipelineRunService


def build_application_services() -> ApplicationServices:
    knowledge = KnowledgeService()
    knowledge.ingest_document(
        course_id="python-backend",
        title="FastAPI Dependency Injection",
        body="FastAPI dependency injection shares request-scoped services across route handlers.",
    )
    admin = User(
        user_id="admin-1",
        email="admin@example.com",
        password_hash=AuthService.hash_password("admin-secret"),
        role=Role.ADMIN,
        organization_id="org-1",
    )
    gap_service = KnowledgeGapService()
    return ApplicationServices(
        auth=AuthService(users=[admin]),
        knowledge=knowledge,
        qa_agent=QAAgent(knowledge_service=knowledge, gap_service=gap_service),
        grading_agent=GradingAgent(),
        resume_agent=ResumeAgent(),
        interview_sessions=InterviewSessionService(),
        pipeline_runs=PipelineRunService(),
    )
