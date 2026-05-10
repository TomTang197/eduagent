from __future__ import annotations

import os
from dataclasses import dataclass

import redis
from minio import Minio
from pymilvus import MilvusClient

from app.agents.grading_agent import GradingAgent
from app.agents.qa_agent import QAAgent
from app.agents.resume_agent import ResumeAgent
from app.core.config import Settings, settings as default_settings
from app.core.jwt import JwtService
from app.core.rbac import Role
from app.domain.identity import User
from app.persistence.postgres import PostgresDatabaseSession
from app.persistence.sql import SqlExecutor
from app.queue.broker import InMemoryBroker, RedisBroker, TaskBroker
import app.queue.tasks  # noqa: F401 – registers task handlers
from app.rag.deepseek import DeepSeekChatProvider, HttpJsonTransport, JsonTransport
from app.rag.embedding import ApiEmbeddingProvider
from app.rag.milvus_store import MilvusConfig, MilvusVectorStore
from app.rag.pipeline import RagPipeline
from app.repositories.audit import PostgresAuditEventRepository
from app.repositories.knowledge import PostgresKnowledgeDocumentRepository
from app.repositories.users import PostgresUserRepository
from app.services.audit_service import AuditService
from app.services.auth_service import AuthService
from app.services.interview_session_service import InterviewSessionService
from app.services.judge0_service import Judge0Service
from app.services.knowledge_gap_service import KnowledgeGapService
from app.services.knowledge_service import KnowledgeService
from app.services.pipeline_run_service import PipelineRunService
from app.storage.object_store import InMemoryObjectStore, MinioObjectStore, ObjectStore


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
    broker: TaskBroker
    object_store: ObjectStore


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
    broker: TaskBroker | None = None,
    object_store: ObjectStore | None = None,
    knowledge: KnowledgeService | None = None,
    judge0_service: Judge0Service | None = None,
) -> ApplicationServices:
    jwt = jwt_service or JwtService("local-development-jwt-secret-key!")
    if knowledge is None:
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
        grading_agent=GradingAgent(judge0_service=judge0_service),
        resume_agent=ResumeAgent(),
        interview_sessions=InterviewSessionService(),
        pipeline_runs=PipelineRunService(),
        broker=broker or InMemoryBroker(),
        object_store=object_store or InMemoryObjectStore(),
    )


def build_runtime_application_services(
    settings: Settings = default_settings,
    session_factory: object | None = None,
    json_transport: JsonTransport | None = None,
) -> ApplicationServices:
    jwt = JwtService(secret=settings.jwt_secret)
    
    # Reranker
    from app.rag.reranker import CohereReranker
    reranker = None
    if settings.cohere_api_key:
        reranker = CohereReranker(api_key=settings.cohere_api_key, transport=json_transport)
        
    # Judge0 Service
    judge0_service = Judge0Service(base_url=settings.judge0_url)

    if settings.service_backend == "memory":
        services = build_application_services(jwt_service=jwt)
        # Update GradingAgent to use Judge0
        services = ApplicationServices(
            auth=services.auth,
            audit=services.audit,
            knowledge=services.knowledge,
            qa_agent=services.qa_agent,
            grading_agent=GradingAgent(judge0_service=judge0_service),
            resume_agent=services.resume_agent,
            interview_sessions=services.interview_sessions,
            pipeline_runs=services.pipeline_runs,
            broker=services.broker,
            object_store=services.object_store,
        )
        rag_pipeline = _build_rag_pipeline(
            settings=settings,
            knowledge=services.knowledge,
            json_transport=json_transport,
            reranker=reranker,
        )
        if rag_pipeline is None:
            return services
        return _with_rag_qa_agent(services=services, rag_pipeline=rag_pipeline)
    
    if settings.service_backend == "postgres":
        factory = session_factory or PostgresDatabaseSession.from_url
        executor = factory(settings.database_url)  # type: ignore[operator]
        
        # Redis Broker
        broker = RedisBroker(redis.from_url(settings.redis_url, decode_responses=True))
        
        # MinIO Object Store
        minio_access = os.getenv("MINIO_ACCESS_KEY", "minioadmin")
        minio_secret = os.getenv("MINIO_SECRET_KEY", "minioadmin")
        minio_client = Minio(
            settings.minio_endpoint,
            access_key=minio_access,
            secret_key=minio_secret,
            secure=False
        )
        object_store = MinioObjectStore(minio_client)
        
        # Milvus Vector Store & Knowledge Service
        if settings.milvus_enabled and settings.embedding_api_key:
            milvus_client = MilvusClient(uri=settings.milvus_uri)
            embedding_provider = ApiEmbeddingProvider(
                api_key=settings.embedding_api_key,
                model=settings.embedding_model,
                endpoint=settings.embedding_endpoint,
                dimensions=settings.embedding_dimensions,
                transport=json_transport,
            )
            vector_store = MilvusVectorStore(
                client=milvus_client,
                embedding_provider=embedding_provider,
                config=MilvusConfig(uri=settings.milvus_uri),
            )
            knowledge = KnowledgeService(
                vector_store=vector_store,
                document_repository=PostgresKnowledgeDocumentRepository(executor),
            )
        else:
            knowledge = KnowledgeService(
                document_repository=PostgresKnowledgeDocumentRepository(executor),
            )

        services = build_repository_backed_services(
            executor=executor, 
            jwt_service=jwt,
            broker=broker,
            object_store=object_store,
            knowledge=knowledge,
            judge0_service=judge0_service,
        )
        rag_pipeline = _build_rag_pipeline(
            settings=settings,
            knowledge=services.knowledge,
            json_transport=json_transport,
            reranker=reranker,
        )
        if rag_pipeline is None:
            return services
        return _with_rag_qa_agent(services=services, rag_pipeline=rag_pipeline)
    raise ValueError(f"Unsupported service backend: {settings.service_backend}")


def _build_rag_pipeline(
    settings: Settings,
    knowledge: KnowledgeService,
    json_transport: JsonTransport | None,
    reranker: Any | None = None,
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
        reranker=reranker,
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
