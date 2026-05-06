import unittest

from app.core.rbac import Permission, Role
from app.domain.identity import Classroom, Course, Organization, User
from app.services.auth_service import AuthService


class IdentityContractTest(unittest.TestCase):
    def test_login_issues_tokens_and_resolves_permissions(self) -> None:
        organization = Organization(organization_id="org-1", name="EduAgent Academy")
        classroom = Classroom(
            classroom_id="class-1",
            organization_id=organization.organization_id,
            name="Backend Cohort",
        )
        course = Course(
            course_id="course-1",
            classroom_id=classroom.classroom_id,
            title="Backend Engineering",
        )
        user = User(
            user_id="teacher-1",
            email="teacher@example.com",
            password_hash=AuthService.hash_password("secret"),
            role=Role.TEACHER,
            organization_id=organization.organization_id,
            classroom_ids=[classroom.classroom_id],
            course_ids=[course.course_id],
        )

        auth = AuthService(users=[user])
        session = auth.login(email="teacher@example.com", password="secret")

        self.assertEqual(session.user.user_id, "teacher-1")
        self.assertTrue(session.access_token)
        self.assertIn(Permission.REVIEW_GRADING, session.permissions)
        self.assertFalse(auth.verify_password(password="wrong", password_hash=user.password_hash))


if __name__ == "__main__":
    unittest.main()
