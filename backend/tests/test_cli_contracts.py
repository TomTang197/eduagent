import unittest

from app.cli import run_cli
from app.persistence.seed import build_seed_commands


class FakeSession:
    def __init__(self) -> None:
        self.applied_versions: set[str] = set()
        self.statements: list[object] = []
        self.events: list[str] = []

    def execute(self, sql_or_command: object) -> None:
        self.statements.append(sql_or_command)

    def fetch_applied_versions(self) -> set[str]:
        return set(self.applied_versions)

    def record_migration(self, version: str) -> None:
        self.applied_versions.add(version)
        self.statements.append(f"record:{version}")

    def begin(self) -> None:
        self.events.append("begin")

    def commit(self) -> None:
        self.events.append("commit")

    def rollback(self) -> None:
        self.events.append("rollback")


class CliContractTest(unittest.TestCase):
    def test_migrate_command_runs_pending_migrations_with_injected_session(self) -> None:
        session = FakeSession()

        exit_code = run_cli(["migrate"], session_factory=lambda: session, output=[])

        self.assertEqual(exit_code, 0)
        self.assertIn("begin", session.events)
        self.assertIn("commit", session.events)
        self.assertIn("0001_initial_core_schema", session.applied_versions)

    def test_migration_status_command_reports_current_version(self) -> None:
        output: list[str] = []

        exit_code = run_cli(["migration-status"], session_factory=FakeSession, output=output)

        self.assertEqual(exit_code, 0)
        self.assertEqual(output, ["Current migration version: 0001_initial_core_schema"])

    def test_seed_command_executes_deterministic_parameterized_commands(self) -> None:
        session = FakeSession()
        output: list[str] = []

        exit_code = run_cli(
            ["seed"],
            session_factory=lambda: session,
            output=output,
            seed_admin_password="local-admin-password",
        )

        self.assertEqual(exit_code, 0)
        self.assertEqual(output, ["Seed data applied: 4 commands"])
        self.assertEqual(len(session.statements), 4)

    def test_seed_commands_do_not_store_plaintext_admin_password(self) -> None:
        commands = build_seed_commands(admin_password="local-admin-password")
        serialized = "\n".join(str(command.parameters) for command in commands)

        self.assertNotIn("local-admin-password", serialized)
        self.assertTrue(any("admin@example.com" in command.parameters for command in commands))


if __name__ == "__main__":
    unittest.main()
