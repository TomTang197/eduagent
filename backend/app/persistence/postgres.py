from __future__ import annotations

import re
from typing import Any

from app.persistence.sql import SqlCommand


def translate_placeholders(statement: str) -> str:
    return re.sub(r"\$\d+", "%s", statement)


class PostgresDatabaseSession:
    def __init__(self, connection: Any) -> None:
        self._connection = connection

    @classmethod
    def from_url(cls, database_url: str) -> "PostgresDatabaseSession":
        try:
            import psycopg
            from psycopg.rows import dict_row
        except ImportError as exc:
            raise RuntimeError(
                "psycopg is required for PostgreSQL runtime sessions. "
                "Install backend runtime dependencies before connecting to PostgreSQL."
            ) from exc
        return cls(psycopg.connect(database_url, row_factory=dict_row))

    def fetch_one(self, command: SqlCommand) -> dict[str, Any] | None:
        with self._connection.cursor() as cursor:
            cursor.execute(translate_placeholders(command.statement), command.parameters)
            row = cursor.fetchone()
        return dict(row) if row is not None else None

    def fetch_all(self, command: SqlCommand) -> list[dict[str, Any]]:
        with self._connection.cursor() as cursor:
            cursor.execute(translate_placeholders(command.statement), command.parameters)
            return [dict(row) for row in cursor.fetchall()]

    def execute(self, sql_or_command: str | SqlCommand) -> None:
        command = (
            SqlCommand(statement=sql_or_command)
            if isinstance(sql_or_command, str)
            else sql_or_command
        )
        with self._connection.cursor() as cursor:
            cursor.execute(translate_placeholders(command.statement), command.parameters)

    def fetch_applied_versions(self) -> set[str]:
        rows = self.fetch_all(
            SqlCommand("SELECT version FROM schema_migrations ORDER BY version")
        )
        return {str(row["version"]) for row in rows}

    def record_migration(self, version: str) -> None:
        self.execute(
            SqlCommand(
                statement=(
                    "INSERT INTO schema_migrations (version) VALUES ($1) "
                    "ON CONFLICT (version) DO NOTHING"
                ),
                parameters=(version,),
            )
        )

    def begin(self) -> None:
        self.execute("BEGIN")

    def commit(self) -> None:
        self._connection.commit()

    def rollback(self) -> None:
        self._connection.rollback()
