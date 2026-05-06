from __future__ import annotations

import hashlib
from dataclasses import dataclass

from app.core.rbac import Permission, RolePolicy
from app.core.security import TokenSigner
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
        signer: TokenSigner | None = None,
    ) -> None:
        self._user_lookup = user_lookup or InMemoryUserCredentialLookup(users or [])
        self._policy = RolePolicy()
        self._signer = signer or TokenSigner("local-auth-secret")

    def login(self, email: str, password: str) -> AuthSession:
        user = self._user_lookup.find_by_email_for_auth(email)
        if user is None or not self.verify_password(password=password, password_hash=user.password_hash):
            raise PermissionError("Invalid credentials")
        access = self._signer.sign(subject=f"access:{user.user_id}", ttl_seconds=900)
        refresh = self._signer.sign(subject=f"refresh:{user.user_id}", ttl_seconds=86_400)
        return AuthSession(
            user=user,
            access_token=access.value,
            refresh_token=refresh.value,
            permissions=self._policy.permissions_for(user.role),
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
