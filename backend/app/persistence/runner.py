from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from app.persistence.catalog import MigrationCatalog


class MigrationConnection(Protocol):
    def execute(self, sql: str) -> None:
        pass

    def fetch_applied_versions(self) -> set[str]:
        pass

    def record_migration(self, version: str) -> None:
        pass

    def begin(self) -> None:
        pass

    def commit(self) -> None:
        pass

    def rollback(self) -> None:
        pass


@dataclass(frozen=True)
class MigrationRunResult:
    applied_versions: list[str]


class MigrationRunner:
    def __init__(self, catalog: MigrationCatalog) -> None:
        self._catalog = catalog

    def apply_pending(self, connection: MigrationConnection) -> MigrationRunResult:
        self._ensure_history_table(connection)
        applied_versions = connection.fetch_applied_versions()
        pending = [
            migration
            for migration in self._catalog.migrations
            if migration.version not in applied_versions
        ]
        if not pending:
            return MigrationRunResult(applied_versions=[])

        applied: list[str] = []
        connection.begin()
        try:
            for migration in pending:
                connection.execute(migration.sql)
                connection.record_migration(migration.version)
                applied.append(migration.version)
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        return MigrationRunResult(applied_versions=applied)

    def _ensure_history_table(self, connection: MigrationConnection) -> None:
        connection.execute(
            """
CREATE TABLE IF NOT EXISTS schema_migrations (
    version TEXT PRIMARY KEY,
    applied_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
""".strip()
        )
