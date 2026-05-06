"""FastAPI dependency injection for authentication and authorization.

These dependencies extract and validate JWTs from the Authorization header,
resolve the current user identity, and enforce permission checks on routes.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from app.core.jwt import JwtError, JwtService, TokenPayload
from app.core.rbac import Permission, Role

try:
    from fastapi import Depends, Header, HTTPException
except ImportError:  # pragma: no cover – lightweight test environments
    Depends = None  # type: ignore[assignment]
    Header = None  # type: ignore[assignment]
    HTTPException = Exception  # type: ignore[assignment, misc]


@dataclass(frozen=True)
class CurrentUser:
    """Resolved identity of the authenticated caller."""

    user_id: str
    role: Role
    permissions: list[str]


def build_get_current_user(jwt_service: JwtService) -> Callable[..., CurrentUser]:
    """Factory that returns a FastAPI dependency bound to a JwtService."""

    def get_current_user(
        authorization: str = Header(default=""),  # type: ignore[misc]
    ) -> CurrentUser:
        token = _extract_bearer_token(authorization)
        try:
            payload: TokenPayload = jwt_service.decode(token)
        except JwtError:
            raise HTTPException(status_code=401, detail="Invalid or expired token")

        return CurrentUser(
            user_id=payload.user_id,
            role=Role(payload.role),
            permissions=payload.permissions,
        )

    return get_current_user


def require_permission(permission: Permission) -> Callable[..., Any]:
    """Return a FastAPI dependency that verifies the caller holds *permission*."""

    def _check(current_user: CurrentUser = Depends(lambda: None)) -> CurrentUser:  # type: ignore[misc]
        # NOTE: The actual Depends(get_current_user) is injected at wiring
        # time in main.py via `require_permission_dependency()` below.
        if permission.value not in current_user.permissions:
            raise HTTPException(
                status_code=403,
                detail=f"Missing required permission: {permission.value}",
            )
        return current_user

    return _check


def require_permission_dependency(
    permission: Permission,
    get_current_user: Callable[..., CurrentUser],
) -> Callable[..., CurrentUser]:
    """Concrete dependency that chains get_current_user → permission check."""

    def _guard(
        current_user: CurrentUser = Depends(get_current_user),  # type: ignore[misc]
    ) -> CurrentUser:
        if permission.value not in current_user.permissions:
            raise HTTPException(
                status_code=403,
                detail=f"Missing required permission: {permission.value}",
            )
        return current_user

    return _guard


def _extract_bearer_token(header_value: str) -> str:
    if not header_value:
        raise HTTPException(status_code=401, detail="Missing Authorization header")
    parts = header_value.split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        raise HTTPException(status_code=401, detail="Invalid Authorization header format")
    return parts[1]
