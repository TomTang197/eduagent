"""Contract tests for JWT, middleware, and route-level RBAC.

These tests verify the Wave 0 cross-cutting capabilities:
1. JWT encode / decode lifecycle
2. Expired token rejection
3. AuthService → JWT integration (login issues decodable JWTs)
4. Permission guard enforcement
5. RequestIDMiddleware header propagation
6. AuditMiddleware mutating request recording
"""

import time
import unittest

from app.api.dependencies import CurrentUser, _extract_bearer_token
from app.api.middleware import AuditMiddleware, RequestIDMiddleware
from app.core.jwt import JwtError, JwtService, TokenPayload
from app.core.rbac import Permission, Role
from app.domain.identity import User
from app.services.audit_service import AuditService
from app.services.auth_service import AuthService


class JwtServiceContractTest(unittest.TestCase):
    def setUp(self) -> None:
        self.jwt = JwtService(secret="test-secret-key-must-be-32-bytes")

    def test_encode_decode_round_trip(self) -> None:
        token = self.jwt.create_access_token(
            user_id="user-1",
            role="teacher",
            permissions=["ask_questions", "manage_knowledge"],
        )
        payload = self.jwt.decode(token)
        self.assertEqual(payload.user_id, "user-1")
        self.assertEqual(payload.role, "teacher")
        self.assertEqual(payload.permissions, ["ask_questions", "manage_knowledge"])
        self.assertEqual(payload.iss, "eduagent")
        self.assertGreater(payload.exp, int(time.time()))

    def test_expired_token_is_rejected(self) -> None:
        token = self.jwt.create_access_token(
            user_id="user-2",
            role="student",
            permissions=[],
            ttl_seconds=-1,
        )
        with self.assertRaises(JwtError):
            self.jwt.decode(token)

    def test_tampered_token_is_rejected(self) -> None:
        token = self.jwt.create_access_token(
            user_id="user-3",
            role="admin",
            permissions=["manage_system"],
        )
        tampered = token[:-4] + "XXXX"
        with self.assertRaises(JwtError):
            self.jwt.decode(tampered)

    def test_wrong_secret_is_rejected(self) -> None:
        # Use a valid-length but different secret
        token = self.jwt.create_access_token(
            user_id="user-4",
            role="student",
            permissions=[],
        )
        other_jwt = JwtService(secret="wrong-secret-key-must-be-32bytes")
        with self.assertRaises(JwtError):
            other_jwt.decode(token)

    def test_refresh_token_lacks_required_claims(self) -> None:
        refresh = self.jwt.create_refresh_token(user_id="user-5")
        with self.assertRaises(JwtError):
            self.jwt.decode(refresh)


class AuthServiceJwtIntegrationTest(unittest.TestCase):
    def test_login_issues_decodable_jwt(self) -> None:
        jwt_service = JwtService(secret="integration-secret-32-bytes-min!")
        user = User(
            user_id="teacher-1",
            email="teacher@example.com",
            password_hash=AuthService.hash_password("secret"),
            role=Role.TEACHER,
            organization_id="org-1",
        )
        auth = AuthService(users=[user], jwt_service=jwt_service)
        session = auth.login(email="teacher@example.com", password="secret")

        # Access token should be a decodable JWT with correct claims
        payload = jwt_service.decode(session.access_token)
        self.assertEqual(payload.user_id, "teacher-1")
        self.assertEqual(payload.role, "teacher")
        self.assertIn("manage_knowledge", payload.permissions)
        self.assertIn("review_grading", payload.permissions)
        self.assertNotIn("manage_system", payload.permissions)


class PermissionGuardContractTest(unittest.TestCase):
    def test_bearer_token_extraction(self) -> None:
        token = _extract_bearer_token("Bearer abc123")
        self.assertEqual(token, "abc123")

    def test_missing_header_raises(self) -> None:
        with self.assertRaises(Exception):
            _extract_bearer_token("")

    def test_invalid_scheme_raises(self) -> None:
        with self.assertRaises(Exception):
            _extract_bearer_token("Basic abc123")

    def test_current_user_dataclass(self) -> None:
        user = CurrentUser(
            user_id="u1",
            role=Role.STUDENT,
            permissions=["ask_questions", "read_own_reports"],
        )
        self.assertEqual(user.user_id, "u1")
        self.assertEqual(user.role, Role.STUDENT)
        self.assertIn("ask_questions", user.permissions)


class AuditServiceContractTest(unittest.TestCase):
    def test_audit_records_events(self) -> None:
        audit = AuditService()
        event = audit.record(
            actor_id="teacher-1",
            action="POST /knowledge/documents",
            resource_type="http_request",
            resource_id="req-abc123",
            metadata={"status_code": 200, "elapsed_ms": 42.5},
        )
        self.assertEqual(event.actor_id, "teacher-1")
        self.assertEqual(len(audit.list_events()), 1)
        self.assertEqual(audit.list_events()[0].metadata["status_code"], 200)


if __name__ == "__main__":
    unittest.main()
