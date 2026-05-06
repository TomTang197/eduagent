from __future__ import annotations

from dataclasses import dataclass
from importlib import resources


@dataclass(frozen=True)
class Migration:
    version: str
    file_name: str
    sql: str


@dataclass(frozen=True)
class MigrationCatalog:
    migrations: list[Migration]

    @classmethod
    def load_default(cls) -> "MigrationCatalog":
        migration_files = sorted(
            file_name
            for file_name in resources.files("app.persistence.migrations").iterdir()
            if file_name.name.endswith(".sql")
        )
        migrations = [
            Migration(
                version=file_path.name.removesuffix(".sql"),
                file_name=file_path.name,
                sql=file_path.read_text(encoding="utf-8"),
            )
            for file_path in migration_files
        ]
        return cls(migrations=migrations)

    def current_version(self) -> str:
        if not self.migrations:
            raise RuntimeError("No database migrations are registered")
        return self.migrations[-1].version

    def combined_sql(self) -> str:
        return "\n\n".join(migration.sql for migration in self.migrations)
