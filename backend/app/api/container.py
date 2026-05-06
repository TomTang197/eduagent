from __future__ import annotations

from dataclasses import dataclass

from app.agents.grading_agent import GradingAgent
from app.agents.qa_agent import QAAgent
from app.agents.resume_agent import ResumeAgent
from app.core.config import Settings, settings as default_settings
from app.core.rbac import Role
from app.domain.identity import User
from app.persistence.postgres import PostgresDatabaseSession
from app.persistence.sql import SqlExecutor
from app.repositories.audit import PostgresAuditEventRepository
from app.repositories.knowledge import PostgresKnowledgeDocumentRepository
from app.repositories.users import PostgresUserRepository
from app.services.audit_service import AuditService
from app.services.auth_service import AuthService
from app.services.interview_session_service import InterviewSessionService
from app.services.knowledge_gap_service import KnowledgeGapService
from app.services.knowledge_service import KnowledgeService
from app.services.pipeline_run_service import PipelineRunService


@dataclass(frozen=True)
class ApplicationServices:
    auth: AuthService
    audit: AuditService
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
        audit=AuditService(),
        knowledge=knowledge,
        qa_agent=QAAgent(knowledge_service=knowledge, gap_service=gap_service),
        grading_agent=GradingAgent(),
        resume_agent=ResumeAgent(),
        interview_sessions=InterviewSessionService(),
        pipeline_runs=PipelineRunService(),
    )


def build_repository_backed_services(executor: SqlExecutor) -> ApplicationServices:
    knowledge = KnowledgeService(
        document_repository=PostgresKnowledgeDocumentRepository(executor),
    )
    knowledge.ingest_document(
        course_id="python-backend",
        title="FastAPI Dependency Injection",
        body="FastAPI dependency injection shares request-scoped services across route handlers.",
    )
    gap_service = KnowledgeGapService()
    return ApplicationServices(
        auth=AuthService(user_lookup=PostgresUserRepository(executor)),
        audit=AuditService(event_repository=PostgresAuditEventRepository(executor)),
        knowledge=knowledge,
        qa_agent=QAAgent(knowledge_service=knowledge, gap_service=gap_service),
        grading_agent=GradingAgent(),
        resume_agent=ResumeAgent(),
        interview_sessions=InterviewSessionService(),
        pipeline_runs=PipelineRunService(),
    )


def build_runtime_application_services(
    settings: Settings = default_settings,
    session_factory: object | None = None,
) -> ApplicationServices:
    if settings.service_backend == "memory":
        return build_application_services()
    if settings.service_backend == "postgres":
        factory = session_factory or PostgresDatabaseSession.from_url
        executor = factory(settings.database_url)  # type: ignore[operator]
        return build_repository_backed_services(executor)
    raise ValueError(f"Unsupported service backend: {settings.service_backend}")
