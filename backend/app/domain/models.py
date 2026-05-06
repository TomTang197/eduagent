from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4


def new_id(prefix: str) -> str:
    return f"{prefix}-{uuid4().hex[:12]}"


@dataclass(frozen=True)
class AuditEvent:
    actor_id: str
    action: str
    resource_type: str
    resource_id: str
    event_id: str = field(default_factory=lambda: new_id("audit"))
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class KnowledgeChunk:
    chunk_id: str
    document_id: str
    course_id: str
    text: str
    position: int
    metadata: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class KnowledgeDocument:
    document_id: str
    course_id: str
    title: str
    body: str
    chunks: list[KnowledgeChunk]


@dataclass(frozen=True)
class Citation:
    document_id: str
    chunk_id: str
    title: str
    score: float


@dataclass(frozen=True)
class AgentAnswer:
    answer: str
    confidence: float
    citations: list[Citation]
    low_confidence: bool
    trace: dict[str, Any]


@dataclass(frozen=True)
class GradingResult:
    submission_id: str
    score: float
    max_score: float
    status: str
    feedback: list[str]
    weak_points: list[str]


@dataclass(frozen=True)
class ResumeDimension:
    name: str
    score: float
    evidence: str


@dataclass(frozen=True)
class ResumeSuggestion:
    priority: str
    source_excerpt: str
    recommendation: str


@dataclass(frozen=True)
class ResumeReviewResult:
    resume_id: str
    target_role: str
    dimensions: list[ResumeDimension]
    suggestions: list[ResumeSuggestion]


@dataclass(frozen=True)
class InterviewResult:
    interview_id: str
    final_state: str
    questions: list[str]
    scores: dict[str, float]
    recommendations: list[str]


@dataclass(frozen=True)
class PipelineStep:
    name: str
    status: str
    output: dict[str, Any]


@dataclass(frozen=True)
class PipelineResult:
    pipeline_id: str
    status: str
    steps: list[PipelineStep]
