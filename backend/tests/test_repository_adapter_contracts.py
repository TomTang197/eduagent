from __future__ import annotations

import unittest
from datetime import datetime, timezone
from typing import Any

from app.core.rbac import Role
from app.domain.models import AuditEvent, KnowledgeChunk, KnowledgeDocument
from app.persistence.sql import SqlCommand
from app.repositories.audit import PostgresAuditEventRepository
from app.repositories.knowledge import PostgresKnowledgeDocumentRepository
from app.repositories.users import PostgresUserRepository


class RecordingSqlExecutor:
    def __init__(
        self,
        *,
        fetch_one_rows: list[dict[str, Any] | None] | None = None,
        fetch_all_rows: list[list[dict[str, Any]]] | None = None,
    ) -> None:
        self.commands: list[SqlCommand] = []
        self._fetch_one_rows = fetch_one_rows or []
        self._fetch_all_rows = fetch_all_rows or []

    def fetch_one(self, command: SqlCommand) -> dict[str, Any] | None:
        self.commands.append(command)
        return self._fetch_one_rows.pop(0) if self._fetch_one_rows else None

    def fetch_all(self, command: SqlCommand) -> list[dict[str, Any]]:
        self.commands.append(command)
        return self._fetch_all_rows.pop(0) if self._fetch_all_rows else []

    def execute(self, command: SqlCommand) -> None:
        self.commands.append(command)


class RepositoryAdapterContractTest(unittest.TestCase):
    def test_user_repository_uses_parameterized_email_lookup_and_maps_auth_user(self) -> None:
        executor = RecordingSqlExecutor(
            fetch_one_rows=[
                {
                    "user_id": "teacher-1",
                    "email": "Teacher@Example.com",
                    "password_hash": "hashed-secret",
                    "role": "teacher",
                    "organization_id": "org-1",
                    "classroom_ids": ["class-1"],
                    "course_ids": ["course-1"],
                }
            ]
        )
        repository = PostgresUserRepository(executor)

        user = repository.find_by_email_for_auth("Teacher@Example.com")

        self.assertIsNotNone(user)
        self.assertEqual(user.user_id, "teacher-1")
        self.assertEqual(user.role, Role.TEACHER)
        self.assertEqual(user.classroom_ids, ["class-1"])
        command = executor.commands[0]
        self.assertNotIn("Teacher@Example.com", command.statement)
        self.assertEqual(command.parameters, ("teacher@example.com",))

    def test_user_profile_lookup_does_not_select_or_return_password_hash(self) -> None:
        executor = RecordingSqlExecutor(
            fetch_one_rows=[
                {
                    "user_id": "student-1",
                    "email": "student@example.com",
                    "role": "student",
                    "organization_id": "org-1",
                    "classroom_ids": ["class-1"],
                    "course_ids": ["course-1"],
                }
            ]
        )
        repository = PostgresUserRepository(executor)

        profile = repository.find_profile_by_id("student-1")

        self.assertIsNotNone(profile)
        self.assertEqual(profile.user_id, "student-1")
        self.assertEqual(profile.role, Role.STUDENT)
        self.assertFalse(hasattr(profile, "password_hash"))
        self.assertNotIn("password_hash", executor.commands[0].statement.lower())
        self.assertEqual(executor.commands[0].parameters, ("student-1",))

    def test_audit_repository_persists_events_with_parameterized_json_metadata(self) -> None:
        created_at = datetime(2026, 5, 6, 8, 0, tzinfo=timezone.utc)
        event = AuditEvent(
            event_id="audit-1",
            actor_id="teacher-1",
            action="grading.reviewed",
            resource_type="exam_submission",
            resource_id="submission-1",
            metadata={"score": 8},
            created_at=created_at,
        )
        executor = RecordingSqlExecutor()
        repository = PostgresAuditEventRepository(executor)

        repository.append(event)

        command = executor.commands[0]
        self.assertIn("INSERT INTO audit_events", command.statement)
        self.assertNotIn("grading.reviewed", command.statement)
        self.assertEqual(
            command.parameters,
            (
                "audit-1",
                "teacher-1",
                "grading.reviewed",
                "exam_submission",
                "submission-1",
                {"score": 8},
                created_at,
            ),
        )

    def test_audit_repository_maps_resource_rows_to_domain_events(self) -> None:
        created_at = datetime(2026, 5, 6, 8, 5, tzinfo=timezone.utc)
        executor = RecordingSqlExecutor(
            fetch_all_rows=[
                [
                    {
                        "event_id": "audit-2",
                        "actor_id": "admin-1",
                        "action": "knowledge.created",
                        "resource_type": "knowledge_document",
                        "resource_id": "doc-1",
                        "metadata": {"course_id": "course-1"},
                        "created_at": created_at,
                    }
                ]
            ]
        )
        repository = PostgresAuditEventRepository(executor)

        events = repository.list_for_resource(
            resource_type="knowledge_document",
            resource_id="doc-1",
        )

        self.assertEqual(events, [
            AuditEvent(
                event_id="audit-2",
                actor_id="admin-1",
                action="knowledge.created",
                resource_type="knowledge_document",
                resource_id="doc-1",
                metadata={"course_id": "course-1"},
                created_at=created_at,
            )
        ])
        command = executor.commands[0]
        self.assertNotIn("knowledge_document", command.statement)
        self.assertEqual(command.parameters, ("knowledge_document", "doc-1"))

    def test_knowledge_repository_persists_document_and_chunks_with_parameterized_sql(self) -> None:
        document = KnowledgeDocument(
            document_id="doc-1",
            course_id="course-1",
            title="FastAPI Basics",
            body="Dependency injection shares request scoped services.",
            chunks=[
                KnowledgeChunk(
                    chunk_id="chunk-1",
                    document_id="doc-1",
                    course_id="course-1",
                    text="Dependency injection shares request scoped services.",
                    position=0,
                    metadata={"title": "FastAPI Basics"},
                )
            ],
        )
        executor = RecordingSqlExecutor()
        repository = PostgresKnowledgeDocumentRepository(executor)

        repository.save(document)

        document_command, chunk_command = executor.commands
        self.assertIn("INSERT INTO knowledge_documents", document_command.statement)
        self.assertNotIn(document.body, document_command.statement)
        self.assertEqual(
            document_command.parameters,
            ("doc-1", "course-1", "FastAPI Basics", document.body, {}),
        )
        self.assertIn("INSERT INTO knowledge_chunks", chunk_command.statement)
        self.assertEqual(
            chunk_command.parameters,
            (
                "chunk-1",
                "doc-1",
                "course-1",
                "Dependency injection shares request scoped services.",
                0,
                {"title": "FastAPI Basics"},
            ),
        )


if __name__ == "__main__":
    unittest.main()
