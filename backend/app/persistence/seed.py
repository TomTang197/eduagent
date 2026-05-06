from __future__ import annotations

import json

from app.services.auth_service import AuthService
from app.persistence.sql import SqlCommand


def build_seed_commands(admin_password: str) -> list[SqlCommand]:
    password_hash = AuthService.hash_password(admin_password)
    return [
        SqlCommand(
            statement="""
INSERT INTO organizations (organization_id, name)
VALUES ($1, $2)
ON CONFLICT (organization_id) DO UPDATE SET name = EXCLUDED.name
""".strip(),
            parameters=("org-1", "EduAgent Academy"),
        ),
        SqlCommand(
            statement="""
INSERT INTO classrooms (classroom_id, organization_id, name)
VALUES ($1, $2, $3)
ON CONFLICT (classroom_id) DO UPDATE SET name = EXCLUDED.name
""".strip(),
            parameters=("class-1", "org-1", "Backend Cohort"),
        ),
        SqlCommand(
            statement="""
INSERT INTO courses (course_id, classroom_id, title)
VALUES ($1, $2, $3)
ON CONFLICT (course_id) DO UPDATE SET title = EXCLUDED.title
""".strip(),
            parameters=("python-backend", "class-1", "Backend Engineering"),
        ),
        SqlCommand(
            statement="""
INSERT INTO users (
    user_id,
    organization_id,
    email,
    password_hash,
    role,
    classroom_ids,
    course_ids
)
VALUES ($1, $2, $3, $4, $5, $6::JSONB, $7::JSONB)
ON CONFLICT (user_id) DO UPDATE SET
    email = EXCLUDED.email,
    password_hash = EXCLUDED.password_hash,
    role = EXCLUDED.role,
    classroom_ids = EXCLUDED.classroom_ids,
    course_ids = EXCLUDED.course_ids
""".strip(),
            parameters=(
                "admin-1",
                "org-1",
                "admin@example.com",
                password_hash,
                "admin",
                json.dumps(["class-1"]),
                json.dumps(["python-backend"]),
            ),
        ),
    ]


def apply_seed(session: object, admin_password: str) -> int:
    commands = build_seed_commands(admin_password=admin_password)
    for command in commands:
        session.execute(command)  # type: ignore[attr-defined]
    return len(commands)
