from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from app.core.rbac import Role
from app.domain.identity import User
from app.persistence.sql import SqlCommand, SqlExecutor


@dataclass(frozen=True)
class UserProfile:
    user_id: str
    email: str
    role: Role
    organization_id: str
    classroom_ids: list[str] = field(default_factory=list)
    course_ids: list[str] = field(default_factory=list)


class PostgresUserRepository:
    def __init__(self, executor: SqlExecutor) -> None:
        self._executor = executor

    def find_by_email_for_auth(self, email: str) -> User | None:
        command = SqlCommand(
            statement="""
SELECT user_id, email, password_hash, role, organization_id, classroom_ids, course_ids
FROM users
WHERE lower(email) = $1
LIMIT 1
""".strip(),
            parameters=(email.lower(),),
        )
        row = self._executor.fetch_one(command)
        if row is None:
            return None
        return self._map_user(row)

    def find_profile_by_id(self, user_id: str) -> UserProfile | None:
        command = SqlCommand(
            statement="""
SELECT user_id, email, role, organization_id, classroom_ids, course_ids
FROM users
WHERE user_id = $1
LIMIT 1
""".strip(),
            parameters=(user_id,),
        )
        row = self._executor.fetch_one(command)
        if row is None:
            return None
        return UserProfile(
            user_id=str(row["user_id"]),
            email=str(row["email"]),
            role=Role(str(row["role"])),
            organization_id=str(row["organization_id"]),
            classroom_ids=_string_list(row.get("classroom_ids")),
            course_ids=_string_list(row.get("course_ids")),
        )

    def _map_user(self, row: dict[str, Any]) -> User:
        return User(
            user_id=str(row["user_id"]),
            email=str(row["email"]),
            password_hash=str(row["password_hash"]),
            role=Role(str(row["role"])),
            organization_id=str(row["organization_id"]),
            classroom_ids=_string_list(row.get("classroom_ids")),
            course_ids=_string_list(row.get("course_ids")),
        )


def _string_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list | tuple):
        return [str(item) for item in value]
    return [str(value)]
