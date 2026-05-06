from __future__ import annotations

import unittest
from typing import Any

from app.api.container import build_repository_backed_services
from app.api.handlers import EduAgentApi
from app.api.schemas import LoginRequest, QuestionRequest
from app.persistence.sql import SqlCommand
from app.services.auth_service import AuthService


class RecordingSqlExecutor:
    def __init__(self) -> None:
        self.commands: list[SqlCommand] = []

    def fetch_one(self, command: SqlCommand) -> dict[str, Any] | None:
        self.commands.append(command)
        if "FROM users" in command.statement:
            return {
                "user_id": "admin-1",
                "email": "admin@example.com",
                "password_hash": AuthService.hash_password("admin-secret"),
                "role": "admin",
                "organization_id": "org-1",
                "classroom_ids": [],
                "course_ids": ["python-backend"],
            }
        return None

    def fetch_all(self, command: SqlCommand) -> list[dict[str, Any]]:
        self.commands.append(command)
        return []

    def execute(self, command: SqlCommand) -> None:
        self.commands.append(command)


class RepositoryBackedContainerContractTest(unittest.TestCase):
    def test_repository_backed_services_support_login_knowledge_and_audit_without_database(self) -> None:
        executor = RecordingSqlExecutor()
        services = build_repository_backed_services(executor)
        api = EduAgentApi(services)

        session = api.login(LoginRequest(email="admin@example.com", password="admin-secret"))
        self.assertEqual(session.user_id, "admin-1")
        self.assertEqual(session.role, "admin")

        answer = api.answer_question(
            QuestionRequest(
                question="How does FastAPI dependency injection work?",
                course_id="python-backend",
                conversation_id="conversation-repository-1",
            )
        )
        self.assertGreater(len(answer.citations), 0)

        event = services.audit.record(
            actor_id=session.user_id,
            action="knowledge.answered",
            resource_type="conversation",
            resource_id="conversation-repository-1",
            metadata={"course_id": "python-backend"},
        )
        self.assertEqual(event.action, "knowledge.answered")

        statements = [command.statement for command in executor.commands]
        self.assertTrue(any("FROM users" in statement for statement in statements))
        self.assertTrue(any("INSERT INTO knowledge_documents" in statement for statement in statements))
        self.assertTrue(any("INSERT INTO knowledge_chunks" in statement for statement in statements))
        self.assertTrue(any("INSERT INTO audit_events" in statement for statement in statements))


if __name__ == "__main__":
    unittest.main()
