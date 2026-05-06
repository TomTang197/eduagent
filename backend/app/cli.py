from __future__ import annotations

import os
import sys
from collections.abc import Callable

from app.core.config import settings
from app.persistence.catalog import MigrationCatalog
from app.persistence.postgres import PostgresDatabaseSession
from app.persistence.runner import MigrationRunner
from app.persistence.seed import apply_seed


SessionFactory = Callable[[], object]


def build_postgres_session() -> PostgresDatabaseSession:
    return PostgresDatabaseSession.from_url(settings.database_url)


def run_cli(
    argv: list[str],
    session_factory: SessionFactory = build_postgres_session,
    output: list[str] | None = None,
    seed_admin_password: str | None = None,
) -> int:
    if not argv:
        _emit("Usage: python -m app.cli [migrate|migration-status|seed]", output)
        return 2

    command = argv[0]
    catalog = MigrationCatalog.load_default()

    if command == "migration-status":
        _emit(f"Current migration version: {catalog.current_version()}", output)
        return 0

    session = session_factory()
    if command == "migrate":
        result = MigrationRunner(catalog).apply_pending(session)  # type: ignore[arg-type]
        _emit(f"Applied migrations: {len(result.applied_versions)}", output)
        return 0

    if command == "seed":
        password = seed_admin_password or os.getenv(
            "EDUAGENT_SEED_ADMIN_PASSWORD",
            "local-admin-password",
        )
        applied_count = apply_seed(session=session, admin_password=password)
        _emit(f"Seed data applied: {applied_count} commands", output)
        return 0

    _emit(f"Unknown command: {command}", output)
    return 2


def _emit(message: str, output: list[str] | None) -> None:
    if output is not None:
        output.append(message)
    else:
        print(message)


def main() -> int:
    return run_cli(sys.argv[1:])


if __name__ == "__main__":
    raise SystemExit(main())
