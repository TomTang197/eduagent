from __future__ import annotations

try:
    from fastapi import FastAPI
except ImportError:
    FastAPI = None  # type: ignore[assignment]

from app.api.container import build_runtime_application_services
from app.api.handlers import EduAgentApi
from app.api.schemas import (
    GradingSubmissionRequest,
    InterviewStartRequest,
    LoginRequest,
    PipelineRunRequest,
    QuestionRequest,
    ResumeReviewRequest,
)
from app.core.config import settings


if FastAPI is not None:
    app = FastAPI(title=settings.app_name)
    api = EduAgentApi(build_runtime_application_services(settings=settings))

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "service": settings.app_name, "environment": settings.app_env}

    @app.post("/auth/login")
    def login(request: LoginRequest) -> object:
        return api.login(request)

    @app.post("/qa/answer")
    def answer_question(request: QuestionRequest) -> object:
        return api.answer_question(request)

    @app.post("/grading/submissions")
    def grade_submission(request: GradingSubmissionRequest) -> object:
        return api.grade_submission(request)

    @app.post("/resumes/reviews")
    def review_resume(request: ResumeReviewRequest) -> object:
        return api.review_resume(request)

    @app.post("/interviews")
    def start_interview(request: InterviewStartRequest) -> object:
        return api.start_interview(request)

    @app.post("/pipelines/run")
    def run_pipeline(request: PipelineRunRequest) -> object:
        return api.run_pipeline(request)
else:
    app = None
