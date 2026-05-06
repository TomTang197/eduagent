from __future__ import annotations

import hashlib
import hmac
import time
from dataclasses import dataclass


@dataclass(frozen=True)
class SignedToken:
    value: str
    expires_at: int


class TokenSigner:
    def __init__(self, secret: str) -> None:
        self._secret = secret.encode("utf-8")

    def sign(self, subject: str, ttl_seconds: int = 300) -> SignedToken:
        expires_at = int(time.time()) + ttl_seconds
        payload = f"{subject}:{expires_at}"
        signature = hmac.new(self._secret, payload.encode("utf-8"), hashlib.sha256).hexdigest()
        return SignedToken(value=f"{payload}:{signature}", expires_at=expires_at)

    def verify(self, token: str) -> bool:
        parts = token.rsplit(":", 2)
        if len(parts) != 3:
            return False
        subject, expires_at, signature = parts
        if int(expires_at) < int(time.time()):
            return False
        expected = hmac.new(
            self._secret,
            f"{subject}:{expires_at}".encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        return hmac.compare_digest(expected, signature)
