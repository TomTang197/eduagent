from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from app.domain.identity import User
from app.domain.models import AuditEvent, KnowledgeDocument


class UserCredentialLookup(Protocol):
    def find_by_email_for_auth(self, email: str) -> User | None:
        pass


class AuditEventRepository(Protocol):
    def append(self, event: AuditEvent) -> None:
        pass


class KnowledgeDocumentRepository(Protocol):
    def save(self, document: KnowledgeDocument) -> None:
        pass


@dataclass(frozen=True)
class RepositoryBoundary:
    service_name: str
    table_name: str
    responsibility: str


@dataclass(frozen=True)
class RepositoryManifest:
    boundaries: list[RepositoryBoundary]

    @classmethod
    def default(cls) -> "RepositoryManifest":
        return cls(
            boundaries=[
                RepositoryBoundary(
                    service_name="auth",
                    table_name="users",
                    responsibility="user credentials, roles, and membership metadata",
                ),
                RepositoryBoundary(
                    service_name="audit",
                    table_name="audit_events",
                    responsibility="immutable actor and resource activity records",
                ),
                RepositoryBoundary(
                    service_name="knowledge",
                    table_name="knowledge_documents",
                    responsibility="course document metadata and source text",
                ),
                RepositoryBoundary(
                    service_name="grading",
                    table_name="grading_reports",
                    responsibility="teacher-reviewed grading outcomes",
                ),
                RepositoryBoundary(
                    service_name="resume",
                    table_name="resume_reviews",
                    responsibility="six-dimension resume diagnostics and suggestions",
                ),
                RepositoryBoundary(
                    service_name="interview",
                    table_name="interview_sessions",
                    responsibility="stateful interview questions, answers, and reports",
                ),
                RepositoryBoundary(
                    service_name="pipeline",
                    table_name="pipeline_runs",
                    responsibility="multi-agent run state, step progress, and outputs",
                ),
            ]
        )

    def table_for(self, service_name: str) -> str:
        for boundary in self.boundaries:
            if boundary.service_name == service_name:
                return boundary.table_name
        raise KeyError(f"Unknown repository boundary: {service_name}")
