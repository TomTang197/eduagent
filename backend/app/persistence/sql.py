from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol


@dataclass(frozen=True)
class SqlCommand:
    statement: str
    parameters: tuple[Any, ...] = ()


class SqlExecutor(Protocol):
    def fetch_one(self, command: SqlCommand) -> dict[str, Any] | None:
        pass

    def fetch_all(self, command: SqlCommand) -> list[dict[str, Any]]:
        pass

    def execute(self, command: SqlCommand) -> None:
        pass


class DatabaseSession(SqlExecutor, Protocol):
    def begin(self) -> None:
        pass

    def commit(self) -> None:
        pass

    def rollback(self) -> None:
        pass
