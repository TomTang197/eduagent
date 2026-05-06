from __future__ import annotations

from dataclasses import dataclass

from app.agents.grading_agent import GradingAgent
from app.agents.qa_agent import QAAgent
from app.agents.resume_agent import ResumeAgent
from app.core.config import Settings, settings as default_settings
from app.core.jwt import JwtService
from app.core.rbac import Role
from app.domain.identity import User
from app.persistence.postgres import PostgresDatabaseSession
from app.persistence.sql import SqlExecutor
from app.queue.broker import InMemoryBroker
import app.queue.tasks  # noqa: F401 – registers task handlers
from app.rag.deepseek import DeepSeekChatProvider, HttpJsonTransport, JsonTransport
from app.rag.pipeline import RagPipeline
from app.repositories.audit import PostgresAuditEventRepository
from app.repositories.knowledge import PostgresKnowledgeDocumentRepository
from app.repositories.users import PostgresUserRepository
from app.services.audit_service import AuditService
from app.services.auth_service import AuthService
from app.services.interview_session_service import InterviewSessionService
from app.services.knowledge_gap_service import KnowledgeGapService
from app.services.knowledge_service import KnowledgeService
from app.services.pipeline_run_service import PipelineRunService
from app.storage.object_store import InMemoryObjectStore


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
    broker: InMemoryBroker
    object_store: InMemoryObjectStore


def build_application_services(
    jwt_service: JwtService | None = None,
) -> ApplicationServices:
    jwt = jwt_service or JwtService("local-development-jwt-secret-key!")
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
        auth=AuthService(users=[admin], jwt_service=jwt),
        audit=AuditService(),
        knowledge=knowledge,
        qa_agent=QAAgent(knowledge_service=knowledge, gap_service=gap_service),
        grading_agent=GradingAgent(),
        resume_agent=ResumeAgent(),
        interview_sessions=InterviewSessionService(),
        pipeline_runs=PipelineRunService(),
        broker=InMemoryBroker(),
        object_store=InMemoryObjectStore(),
    )


def build_repository_backed_services(
    executor: SqlExecutor,
    rag_pipeline: RagPipeline | None = None,
    jwt_service: JwtService | None = None,
) -> ApplicationServices:
    jwt = jwt_service or JwtService("local-development-jwt-secret-key!")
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
        auth=AuthService(user_lookup=PostgresUserRepository(executor), jwt_service=jwt),
        audit=AuditService(event_repository=PostgresAuditEventRepository(executor)),
        knowledge=knowledge,
        qa_agent=QAAgent(knowledge_service=knowledge, gap_service=gap_service, rag_pipeline=rag_pipeline),
        grading_agent=GradingAgent(),
        resume_agent=ResumeAgent(),
        interview_sessions=InterviewSessionService(),
        pipeline_runs=PipelineRunService(),
        broker=InMemoryBroker(),
        object_store=InMemoryObjectStore(),
    )


def build_runtime_application_services(
    settings: Settings = default_settings,
    session_factory: object | None = None,
    json_transport: JsonTransport | None = None,
) -> ApplicationServices:
    jwt = JwtService(secret=settings.jwt_secret)
    if settings.service_backend == "memory":
        services = build_application_services(jwt_service=jwt)
        rag_pipeline = _build_rag_pipeline(
            settings=settings,
            knowledge=services.knowledge,
            json_transport=json_transport,
        )
        if rag_pipeline is None:
            return services
        return _with_rag_qa_agent(services=services, rag_pipeline=rag_pipeline)
    if settings.service_backend == "postgres":
        factory = session_factory or PostgresDatabaseSession.from_url
        executor = factory(settings.database_url)  # type: ignore[operator]
        services = build_repository_backed_services(executor, jwt_service=jwt)
        rag_pipeline = _build_rag_pipeline(
            settings=settings,
            knowledge=services.knowledge,
            json_transport=json_transport,
        )
        if rag_pipeline is None:
            return services
        return _with_rag_qa_agent(services=services, rag_pipeline=rag_pipeline)
    raise ValueError(f"Unsupported service backend: {settings.service_backend}")


def _build_rag_pipeline(
    settings: Settings,
    knowledge: KnowledgeService,
    json_transport: JsonTransport | None,
) -> RagPipeline | None:
    if not settings.rag_enabled or not settings.llm_api_key:
        return None
    if settings.llm_provider != "deepseek":
        raise ValueError(f"Unsupported LLM provider: {settings.llm_provider}")
    transport = json_transport or HttpJsonTransport()
    provider = DeepSeekChatProvider(
        api_key=settings.llm_api_key,
        model=settings.llm_model,
        endpoint=settings.llm_endpoint,
        transport=transport,
    )
    return RagPipeline.from_knowledge_service(
        knowledge_service=knowledge,
        llm_provider=provider,
    )


def _with_rag_qa_agent(services: ApplicationServices, rag_pipeline: RagPipeline) -> ApplicationServices:
    return ApplicationServices(
        auth=services.auth,
        audit=services.audit,
        knowledge=services.knowledge,
        qa_agent=QAAgent(knowledge_service=services.knowledge, rag_pipeline=rag_pipeline),
        grading_agent=services.grading_agent,
        resume_agent=services.resume_agent,
        interview_sessions=services.interview_sessions,
        pipeline_runs=services.pipeline_runs,
        broker=services.broker,
        object_store=services.object_store,
    )
