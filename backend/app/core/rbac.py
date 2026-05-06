from __future__ import annotations

from enum import StrEnum


class Role(StrEnum):
    STUDENT = "student"
    TEACHER = "teacher"
    ADMIN = "admin"


class Permission(StrEnum):
    ASK_QUESTIONS = "ask_questions"
    READ_OWN_REPORTS = "read_own_reports"
    SUBMIT_EXAMS = "submit_exams"
    UPLOAD_RESUME = "upload_resume"
    MANAGE_KNOWLEDGE = "manage_knowledge"
    REVIEW_GRADING = "review_grading"
    VIEW_COHORT_REPORTS = "view_cohort_reports"
    MANAGE_USERS = "manage_users"
    MANAGE_SYSTEM = "manage_system"
    VIEW_AUDIT_LOGS = "view_audit_logs"


class RolePolicy:
    def __init__(self) -> None:
        self._permissions: dict[Role, set[Permission]] = {
            Role.STUDENT: {
                Permission.ASK_QUESTIONS,
                Permission.READ_OWN_REPORTS,
                Permission.SUBMIT_EXAMS,
                Permission.UPLOAD_RESUME,
            },
            Role.TEACHER: {
                Permission.ASK_QUESTIONS,
                Permission.READ_OWN_REPORTS,
                Permission.MANAGE_KNOWLEDGE,
                Permission.REVIEW_GRADING,
                Permission.VIEW_COHORT_REPORTS,
            },
            Role.ADMIN: set(Permission),
        }

    def allows(self, role: Role, permission: Permission) -> bool:
        return permission in self._permissions[role]

    def permissions_for(self, role: Role) -> set[Permission]:
        return set(self._permissions[role])
