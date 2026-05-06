import unittest

from app.persistence.postgres import PostgresDatabaseSession, translate_placeholders
from app.persistence.sql import SqlCommand


class FakeCursor:
    def __init__(self, rows: list[dict[str, object]] | None = None) -> None:
        self.rows = rows or []
        self.executed: list[tuple[str, tuple[object, ...]]] = []

    def execute(self, statement: str, parameters: tuple[object, ...] = ()) -> None:
        self.executed.append((statement, parameters))

    def fetchone(self) -> dict[str, object] | None:
        return self.rows[0] if self.rows else None

    def fetchall(self) -> list[dict[str, object]]:
        return list(self.rows)

    def __enter__(self) -> "FakeCursor":
        return self

    def __exit__(self, exc_type: object, exc: object, traceback: object) -> None:
        return None


class FakeConnection:
    def __init__(self, rows: list[dict[str, object]] | None = None) -> None:
        self.cursor_instance = FakeCursor(rows)
        self.events: list[str] = []

    def cursor(self) -> FakeCursor:
        return self.cursor_instance

    def commit(self) -> None:
        self.events.append("commit")

    def rollback(self) -> None:
        self.events.append("rollback")


class PostgresAdapterContractTest(unittest.TestCase):
    def test_translates_numbered_placeholders_without_interpolating_values(self) -> None:
        self.assertEqual(
            translate_placeholders("SELECT * FROM users WHERE email = $1 AND role = $2"),
            "SELECT * FROM users WHERE email = %s AND role = %s",
        )

    def test_fetch_one_uses_parameterized_driver_call(self) -> None:
        connection = FakeConnection(rows=[{"user_id": "user-1"}])
        session = PostgresDatabaseSession(connection)

        row = session.fetch_one(
            SqlCommand(
                statement="SELECT * FROM users WHERE email = $1",
                parameters=("admin@example.com",),
            )
        )

        self.assertEqual(row, {"user_id": "user-1"})
        self.assertEqual(
            connection.cursor_instance.executed,
            [("SELECT * FROM users WHERE email = %s", ("admin@example.com",))],
        )

    def test_migration_history_methods_use_schema_migrations_table(self) -> None:
        connection = FakeConnection(rows=[{"version": "0001_initial_core_schema"}])
        session = PostgresDatabaseSession(connection)

        versions = session.fetch_applied_versions()
        session.record_migration("0002_add_runtime")
        session.begin()
        session.commit()
        session.rollback()

        self.assertEqual(versions, {"0001_initial_core_schema"})
        executed_statements = [statement for statement, _ in connection.cursor_instance.executed]
        self.assertIn("SELECT version FROM schema_migrations ORDER BY version", executed_statements)
        self.assertIn(
            "INSERT INTO schema_migrations (version) VALUES (%s) ON CONFLICT (version) DO NOTHING",
            executed_statements,
        )
        self.assertEqual(connection.events, ["commit", "rollback"])


if __name__ == "__main__":
    unittest.main()
