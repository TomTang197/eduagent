from __future__ import annotations

try:
    from fastapi import Depends, FastAPI
except ImportError:
    FastAPI = None  # type: ignore[assignment]
    Depends = None  # type: ignore[assignment]

from app.api.container import build_runtime_application_services
from app.api.dependencies import (
    CurrentUser,
    build_get_current_user,
    require_permission_dependency,
)
from app.api.handlers import EduAgentApi
from app.api.metrics import build_metrics_endpoint
from app.api.middleware import AuditMiddleware, PrometheusMiddleware, RequestIDMiddleware
from app.api.schemas import (
    GradingSubmissionRequest,
    InterviewStartRequest,
    JobSubmitRequest,
    KnowledgeDocumentRequest,
    LoginRequest,
    PipelineRunRequest,
    QuestionRequest,
    ResumeReviewRequest,
)
from app.core.config import settings
from app.core.jwt import JwtService
from app.core.logging import configure_logging
from app.core.prometheus import APP_INFO
from app.core.rbac import Permission


if FastAPI is not None:
    configure_logging(
        json_output=settings.app_env != "local",
        log_level="DEBUG" if settings.app_env == "local" else "INFO",
    )
    APP_INFO.info({"version": "0.1.0", "environment": settings.app_env})

    app = FastAPI(title=settings.app_name)

    # ── Middleware (outermost = first in stack) ──────────────────────────
    services = build_runtime_application_services(settings=settings)
    api = EduAgentApi(services)

    app.add_middleware(RequestIDMiddleware)
    app.add_middleware(PrometheusMiddleware)
    app.add_middleware(AuditMiddleware, audit_service=services.audit)

    # ── JWT wiring ──────────────────────────────────────────────────────
    jwt_service = JwtService(secret=settings.jwt_secret)
    get_current_user = build_get_current_user(jwt_service)

    # Convenience permission guards
    require_ask = require_permission_dependency(Permission.ASK_QUESTIONS, get_current_user)
    require_manage_knowledge = require_permission_dependency(Permission.MANAGE_KNOWLEDGE, get_current_user)
    require_submit_exams = require_permission_dependency(Permission.SUBMIT_EXAMS, get_current_user)
    require_upload_resume = require_permission_dependency(Permission.UPLOAD_RESUME, get_current_user)
    require_manage_system = require_permission_dependency(Permission.MANAGE_SYSTEM, get_current_user)

    # ── Public routes ───────────────────────────────────────────────────
    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "service": settings.app_name, "environment": settings.app_env}
        
    @app.get("/metrics")
    def metrics(request: object) -> object:
        handler = build_metrics_endpoint(services.audit) # type: ignore
        return handler(request)

    @app.post("/auth/login")
    def login(request: LoginRequest) -> object:
        return api.login(request)

    # ── Authenticated routes ────────────────────────────────────────────
    @app.post("/qa/answer")
    def answer_question(
        request: QuestionRequest,
        current_user: CurrentUser = Depends(require_ask),  # type: ignore[misc]
    ) -> object:
        return api.answer_question(request)

    @app.post("/knowledge/documents")
    def register_knowledge_document(
        request: KnowledgeDocumentRequest,
        current_user: CurrentUser = Depends(require_manage_knowledge),  # type: ignore[misc]
    ) -> object:
        return api.register_knowledge_document(request)

    @app.post("/grading/submissions")
    def grade_submission(
        request: GradingSubmissionRequest,
        current_user: CurrentUser = Depends(require_submit_exams),  # type: ignore[misc]
    ) -> object:
        return api.grade_submission(request)

    @app.post("/resumes/reviews")
    def review_resume(
        request: ResumeReviewRequest,
        current_user: CurrentUser = Depends(require_upload_resume),  # type: ignore[misc]
    ) -> object:
        return api.review_resume(request)

    @app.post("/interviews")
    def start_interview(
        request: InterviewStartRequest,
        current_user: CurrentUser = Depends(get_current_user),  # type: ignore[misc]
    ) -> object:
        return api.start_interview(request)

    @app.post("/pipelines/run")
    def run_pipeline(
        request: PipelineRunRequest,
        current_user: CurrentUser = Depends(get_current_user),  # type: ignore[misc]
    ) -> object:
        return api.run_pipeline(request)

    @app.post("/jobs", status_code=202)
    def submit_job(
        request: JobSubmitRequest,
        current_user: CurrentUser = Depends(get_current_user),  # type: ignore[misc]
    ) -> object:
        return api.submit_job(request)

    @app.get("/jobs/{job_id}")
    def job_status(
        job_id: str,
        current_user: CurrentUser = Depends(get_current_user),  # type: ignore[misc]
    ) -> object:
        return api.job_status(job_id)
else:
    app = None
