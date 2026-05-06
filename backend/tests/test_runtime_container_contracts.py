import unittest

from app.api.container import build_runtime_application_services
from app.core.config import Settings
from app.persistence.sql import SqlCommand


class FakeRuntimeExecutor:
    def __init__(self) -> None:
        self.commands: list[SqlCommand] = []

    def fetch_one(self, command: SqlCommand) -> dict[str, object] | None:
        self.commands.append(command)
        if "FROM users" in command.statement:
            return {
                "user_id": "admin-1",
                "email": "admin@example.com",
                "password_hash": "invalid-hash",
                "role": "admin",
                "organization_id": "org-1",
                "classroom_ids": [],
                "course_ids": [],
            }
        return None

    def fetch_all(self, command: SqlCommand) -> list[dict[str, object]]:
        self.commands.append(command)
        return []

    def execute(self, command: SqlCommand) -> None:
        self.commands.append(command)


class RuntimeContainerContractTest(unittest.TestCase):
    def test_memory_backend_remains_default(self) -> None:
        settings = Settings(service_backend="memory")

        services = build_runtime_application_services(settings=settings)

        answer = services.qa_agent.answer(
            question="How does FastAPI dependency injection work?",
            course_id="python-backend",
            conversation_id="runtime-memory-1",
        )
        self.assertGreaterEqual(answer.confidence, 0.5)

    def test_postgres_backend_uses_database_url_and_repository_backed_services(self) -> None:
        created_urls: list[str] = []
        executor = FakeRuntimeExecutor()
        settings = Settings(
            service_backend="postgres",
            database_url="postgresql://example/eduagent",
        )

        services = build_runtime_application_services(
            settings=settings,
            session_factory=lambda database_url: created_urls.append(database_url) or executor,
        )

        services.audit.record(
            actor_id="admin-1",
            action="runtime.selected",
            resource_type="service_backend",
            resource_id="postgres",
        )

        self.assertEqual(created_urls, ["postgresql://example/eduagent"])
        self.assertTrue(any("INSERT INTO audit_events" in command.statement for command in executor.commands))

    def test_unknown_backend_fails_fast(self) -> None:
        settings = Settings(service_backend="unknown")

        with self.assertRaises(ValueError):
            build_runtime_application_services(settings=settings)


if __name__ == "__main__":
    unittest.main()
