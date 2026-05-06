from __future__ import annotations

from dataclasses import dataclass, field

from app.core.rbac import Role


@dataclass(frozen=True)
class Organization:
    organization_id: str
    name: str


@dataclass(frozen=True)
class Classroom:
    classroom_id: str
    organization_id: str
    name: str


@dataclass(frozen=True)
class Course:
    course_id: str
    classroom_id: str
    title: str


@dataclass(frozen=True)
class User:
    user_id: str
    email: str
    password_hash: str
    role: Role
    organization_id: str
    classroom_ids: list[str] = field(default_factory=list)
    course_ids: list[str] = field(default_factory=list)
