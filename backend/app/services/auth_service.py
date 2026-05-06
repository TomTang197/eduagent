from __future__ import annotations

import hashlib
from dataclasses import dataclass

from app.core.jwt import JwtService
from app.core.rbac import Permission, RolePolicy
from app.domain.identity import User
from app.repositories.protocols import UserCredentialLookup


@dataclass(frozen=True)
class AuthSession:
    user: User
    access_token: str
    refresh_token: str
    permissions: set[Permission]


class AuthService:
    def __init__(
        self,
        users: list[User] | None = None,
        *,
        user_lookup: UserCredentialLookup | None = None,
        jwt_service: JwtService | None = None,
    ) -> None:
        self._user_lookup = user_lookup or InMemoryUserCredentialLookup(users or [])
        self._policy = RolePolicy()
        self._jwt_service = jwt_service or JwtService("local-development-jwt-secret-key!")

    def login(self, email: str, password: str) -> AuthSession:
        user = self._user_lookup.find_by_email_for_auth(email)
        if user is None or not self.verify_password(password=password, password_hash=user.password_hash):
            raise PermissionError("Invalid credentials")
        permissions = self._policy.permissions_for(user.role)
        access = self._jwt_service.create_access_token(
            user_id=user.user_id,
            role=user.role.value,
            permissions=sorted(p.value for p in permissions),
        )
        refresh = self._jwt_service.create_refresh_token(user_id=user.user_id)
        return AuthSession(
            user=user,
            access_token=access,
            refresh_token=refresh,
            permissions=permissions,
        )

    @staticmethod
    def hash_password(password: str) -> str:
        return hashlib.sha256(f"eduagent:{password}".encode("utf-8")).hexdigest()

    @staticmethod
    def verify_password(password: str, password_hash: str) -> bool:
        return AuthService.hash_password(password) == password_hash


class InMemoryUserCredentialLookup:
    def __init__(self, users: list[User]) -> None:
        self._users_by_email = {user.email.lower(): user for user in users}

    def find_by_email_for_auth(self, email: str) -> User | None:
        return self._users_by_email.get(email.lower())
