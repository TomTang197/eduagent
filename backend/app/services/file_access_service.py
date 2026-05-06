from __future__ import annotations

from urllib.parse import quote

from app.core.rbac import Permission
from app.core.security import TokenSigner


class FileAccessService:
    def __init__(self, signer: TokenSigner | None = None) -> None:
        self._signer = signer or TokenSigner("local-development-secret")

    def create_signed_url(
        self,
        file_id: str,
        owner_id: str,
        requester_id: str,
        permission: Permission,
    ) -> str:
        if requester_id != owner_id and permission != Permission.VIEW_COHORT_REPORTS:
            raise PermissionError("Requester is not allowed to access this file")
        token = self._signer.sign(subject=f"file:{file_id}:requester:{requester_id}")
        return f"/files/{quote(file_id)}?token={quote(token.value)}"
