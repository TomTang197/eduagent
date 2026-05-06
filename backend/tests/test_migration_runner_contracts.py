import unittest

from app.persistence.catalog import Migration, MigrationCatalog
from app.persistence.runner import MigrationRunner


class FakeDatabaseConnection:
    def __init__(self, applied_versions: set[str] | None = None) -> None:
        self.applied_versions = applied_versions or set()
        self.statements: list[str] = []
        self.transaction_events: list[str] = []

    def execute(self, sql: str) -> None:
        self.statements.append(sql)

    def fetch_applied_versions(self) -> set[str]:
        return set(self.applied_versions)

    def record_migration(self, version: str) -> None:
        self.applied_versions.add(version)
        self.statements.append(f"record:{version}")

    def begin(self) -> None:
        self.transaction_events.append("begin")

    def commit(self) -> None:
        self.transaction_events.append("commit")

    def rollback(self) -> None:
        self.transaction_events.append("rollback")


class MigrationRunnerContractTest(unittest.TestCase):
    def test_runner_applies_only_pending_migrations_inside_transactions(self) -> None:
        catalog = MigrationCatalog(
            migrations=[
                Migration(version="0001_initial_core_schema", file_name="0001.sql", sql="CREATE TABLE one;"),
                Migration(version="0002_add_indexes", file_name="0002.sql", sql="CREATE INDEX two;"),
            ]
        )
        connection = FakeDatabaseConnection(applied_versions={"0001_initial_core_schema"})
        runner = MigrationRunner(catalog=catalog)

        result = runner.apply_pending(connection)

        self.assertEqual(result.applied_versions, ["0002_add_indexes"])
        self.assertIn("CREATE TABLE IF NOT EXISTS schema_migrations", connection.statements[0])
        self.assertNotIn("CREATE TABLE one;", connection.statements)
        self.assertIn("CREATE INDEX two;", connection.statements)
        self.assertEqual(connection.transaction_events, ["begin", "commit"])

    def test_runner_rolls_back_failed_migration(self) -> None:
        class FailingConnection(FakeDatabaseConnection):
            def execute(self, sql: str) -> None:
                super().execute(sql)
                if "BROKEN" in sql:
                    raise RuntimeError("migration failed")

        catalog = MigrationCatalog(
            migrations=[
                Migration(version="0001_broken", file_name="0001.sql", sql="BROKEN;"),
            ]
        )
        connection = FailingConnection()
        runner = MigrationRunner(catalog=catalog)

        with self.assertRaises(RuntimeError):
            runner.apply_pending(connection)

        self.assertEqual(connection.transaction_events, ["begin", "rollback"])
        self.assertNotIn("0001_broken", connection.applied_versions)


if __name__ == "__main__":
    unittest.main()
