from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class RouteManifestItem:
    method: str
    path: str
    name: str


@dataclass(frozen=True)
class LoginRequest:
    email: str
    password: str


@dataclass(frozen=True)
class LoginResponse:
    user_id: str
    role: str
    access_token: str
    refresh_token: str
    permissions: list[str]


@dataclass(frozen=True)
class QuestionRequest:
    question: str
    course_id: str
    conversation_id: str


@dataclass(frozen=True)
class CitationResponse:
    document_id: str
    chunk_id: str
    title: str
    score: float


@dataclass(frozen=True)
class QuestionResponse:
    answer: str
    confidence: float
    low_confidence: bool
    citations: list[CitationResponse]
    trace: dict[str, Any]


@dataclass(frozen=True)
class KnowledgeDocumentRequest:
    course_id: str
    title: str
    body: str


@dataclass(frozen=True)
class KnowledgeDocumentResponse:
    document_id: str
    course_id: str
    title: str
    chunk_count: int


@dataclass(frozen=True)
class GradingSubmissionRequest:
    submission_id: str
    answers: dict[str, str]
    answer_key: dict[str, str]
    rubric: dict[str, str]
    code_tests: dict[str, str]


@dataclass(frozen=True)
class GradingSubmissionResponse:
    submission_id: str
    score: float
    max_score: float
    status: str
    feedback: list[str]
    weak_points: list[str]


@dataclass(frozen=True)
class ResumeReviewRequest:
    resume_id: str
    text: str
    target_role: str


@dataclass(frozen=True)
class ResumeDimensionResponse:
    name: str
    score: float
    evidence: str


@dataclass(frozen=True)
class ResumeSuggestionResponse:
    priority: str
    source_excerpt: str
    recommendation: str


@dataclass(frozen=True)
class ResumeReviewResponse:
    resume_id: str
    target_role: str
    dimensions: list[ResumeDimensionResponse]
    suggestions: list[ResumeSuggestionResponse]


@dataclass(frozen=True)
class InterviewStartRequest:
    student_id: str
    target_role: str
    resume_summary: str


@dataclass(frozen=True)
class InterviewStartResponse:
    session_id: str
    status: str
    first_question: str


@dataclass(frozen=True)
class PipelineRunRequest:
    intent: str
    payload: dict[str, Any]


@dataclass(frozen=True)
class PipelineRunResponse:
    run_id: str
    status: str
    complexity_score: int
    steps: list[dict[str, Any]]


@dataclass(frozen=True)
class JobSubmitRequest:
    task_name: str
    payload: dict[str, Any]
    max_retries: int = 3


@dataclass(frozen=True)
class JobSubmitResponse:
    job_id: str
    status: str


@dataclass(frozen=True)
class JobStatusResponse:
    job_id: str
    task_name: str
    status: str
    result: Any
    error: str | None
    attempts: int

