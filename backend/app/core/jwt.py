"""JWT token encoding, decoding, and verification.

Uses HS256 with a shared secret for local and staging environments.
Swap to RS256 with asymmetric keys for production by replacing the
algorithm and providing public/private key paths.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any

import jwt as pyjwt


_ALGORITHM = "HS256"
_ISSUER = "eduagent"


@dataclass(frozen=True)
class TokenPayload:
    """Decoded JWT payload with validated claims."""

    user_id: str
    role: str
    permissions: list[str]
    exp: int
    iss: str


class JwtService:
    """Stateless JWT encode / decode backed by a symmetric secret."""

    def __init__(self, secret: str) -> None:
        self._secret = secret

    def create_access_token(
        self,
        user_id: str,
        role: str,
        permissions: list[str],
        ttl_seconds: int = 900,
    ) -> str:
        now = int(time.time())
        payload: dict[str, Any] = {
            "sub": user_id,
            "role": role,
            "permissions": permissions,
            "iat": now,
            "exp": now + ttl_seconds,
            "iss": _ISSUER,
        }
        return pyjwt.encode(payload, self._secret, algorithm=_ALGORITHM)

    def create_refresh_token(
        self,
        user_id: str,
        ttl_seconds: int = 86_400,
    ) -> str:
        now = int(time.time())
        payload: dict[str, Any] = {
            "sub": user_id,
            "type": "refresh",
            "iat": now,
            "exp": now + ttl_seconds,
            "iss": _ISSUER,
        }
        return pyjwt.encode(payload, self._secret, algorithm=_ALGORITHM)

    def decode(self, token: str) -> TokenPayload:
        """Decode and validate a JWT.  Raises JwtError on any failure."""
        try:
            data = pyjwt.decode(
                token,
                self._secret,
                algorithms=[_ALGORITHM],
                issuer=_ISSUER,
                options={"require": ["sub", "role", "permissions", "exp", "iss"]},
            )
        except pyjwt.InvalidTokenError as exc:
            raise JwtError(str(exc)) from exc

        return TokenPayload(
            user_id=data["sub"],
            role=data["role"],
            permissions=data["permissions"],
            exp=data["exp"],
            iss=data["iss"],
        )


class JwtError(Exception):
    """Raised when a JWT cannot be decoded or has invalid claims."""
