"""Object storage service with MinIO and in-memory implementations.

Provides a protocol-based ObjectStore for file upload, download,
presigned URL generation, and bucket lifecycle management.
InMemoryObjectStore enables contract testing without a live MinIO.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from io import BytesIO
from typing import Any, Protocol
from uuid import uuid4


# ── Models ──────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class StoredFile:
    file_id: str
    bucket: str
    object_key: str
    content_type: str
    size_bytes: int
    created_at: float


@dataclass(frozen=True)
class PresignedUrl:
    url: str
    expires_at: float
    method: str  # GET or PUT


# ── Bucket definitions ──────────────────────────────────────────────────


BUCKETS = {
    "resumes": {"max_size_bytes": 10 * 1024 * 1024, "allowed_types": {"application/pdf", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"}},
    "exam-submissions": {"max_size_bytes": 5 * 1024 * 1024, "allowed_types": {"application/json", "text/plain"}},
    "knowledge-sources": {"max_size_bytes": 50 * 1024 * 1024, "allowed_types": {"application/pdf", "text/plain", "text/markdown"}},
    "reports": {"max_size_bytes": 20 * 1024 * 1024, "allowed_types": {"application/pdf", "application/json"}},
}

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt", ".md", ".json"}
BLOCKED_EXTENSIONS = {".exe", ".bat", ".sh", ".cmd", ".ps1", ".vbs", ".js", ".msi"}


# ── Protocol ────────────────────────────────────────────────────────────


class ObjectStore(Protocol):
    def ensure_bucket(self, bucket: str) -> None: ...
    def upload(self, bucket: str, object_key: str, data: bytes, content_type: str) -> StoredFile: ...
    def download(self, bucket: str, object_key: str) -> bytes: ...
    def presigned_get_url(self, bucket: str, object_key: str, ttl_seconds: int) -> PresignedUrl: ...
    def presigned_put_url(self, bucket: str, object_key: str, ttl_seconds: int) -> PresignedUrl: ...
    def delete(self, bucket: str, object_key: str) -> None: ...
    def exists(self, bucket: str, object_key: str) -> bool: ...


# ── Validation ──────────────────────────────────────────────────────────


class FileValidationError(Exception):
    """Raised when a file fails upload validation."""


def validate_upload(
    bucket: str,
    file_name: str,
    size_bytes: int,
    content_type: str,
) -> None:
    """Validate file against bucket policy.  Raises FileValidationError on failure."""
    # Extension check
    extension = "." + file_name.rsplit(".", 1)[-1].lower() if "." in file_name else ""
    if extension in BLOCKED_EXTENSIONS:
        raise FileValidationError(f"Blocked file extension: {extension}")

    # Bucket policy check
    policy = BUCKETS.get(bucket)
    if policy is None:
        raise FileValidationError(f"Unknown bucket: {bucket}")

    if size_bytes > policy["max_size_bytes"]:
        max_mb = policy["max_size_bytes"] / (1024 * 1024)
        raise FileValidationError(f"File exceeds maximum size of {max_mb:.0f}MB for bucket {bucket}")

    if content_type not in policy["allowed_types"]:
        raise FileValidationError(f"Content type {content_type} not allowed in bucket {bucket}")


# ── Virus scan placeholder ──────────────────────────────────────────────


class VirusScanResult:
    def __init__(self, clean: bool, details: str = "") -> None:
        self.clean = clean
        self.details = details


class VirusScanner(Protocol):
    def scan(self, data: bytes) -> VirusScanResult: ...


class NoOpVirusScanner:
    """Placeholder scanner that always returns clean.

    Replace with ClamAV or a cloud scanning service in production.
    """

    def scan(self, data: bytes) -> VirusScanResult:
        return VirusScanResult(clean=True, details="no-op scanner: scan skipped")


# ── In-Memory Object Store ──────────────────────────────────────────────


class InMemoryObjectStore:
    """In-memory object store for contract tests — no MinIO SDK required."""

    def __init__(self) -> None:
        self._buckets: dict[str, dict[str, tuple[bytes, str]]] = {}

    def ensure_bucket(self, bucket: str) -> None:
        self._buckets.setdefault(bucket, {})

    def upload(self, bucket: str, object_key: str, data: bytes, content_type: str) -> StoredFile:
        self.ensure_bucket(bucket)
        self._buckets[bucket][object_key] = (data, content_type)
        return StoredFile(
            file_id=f"file-{uuid4().hex[:12]}",
            bucket=bucket,
            object_key=object_key,
            content_type=content_type,
            size_bytes=len(data),
            created_at=time.time(),
        )

    def download(self, bucket: str, object_key: str) -> bytes:
        bucket_data = self._buckets.get(bucket, {})
        if object_key not in bucket_data:
            raise FileNotFoundError(f"{bucket}/{object_key} not found")
        return bucket_data[object_key][0]

    def presigned_get_url(self, bucket: str, object_key: str, ttl_seconds: int) -> PresignedUrl:
        return PresignedUrl(
            url=f"/storage/{bucket}/{object_key}?token=signed-get",
            expires_at=time.time() + ttl_seconds,
            method="GET",
        )

    def presigned_put_url(self, bucket: str, object_key: str, ttl_seconds: int) -> PresignedUrl:
        return PresignedUrl(
            url=f"/storage/{bucket}/{object_key}?token=signed-put",
            expires_at=time.time() + ttl_seconds,
            method="PUT",
        )

    def delete(self, bucket: str, object_key: str) -> None:
        bucket_data = self._buckets.get(bucket, {})
        bucket_data.pop(object_key, None)

    def exists(self, bucket: str, object_key: str) -> bool:
        return object_key in self._buckets.get(bucket, {})


# ── MinIO Object Store ──────────────────────────────────────────────────


class MinioClientProtocol(Protocol):
    """Thin protocol over minio.Minio to keep tests SDK-free."""

    def bucket_exists(self, bucket_name: str) -> bool: ...
    def make_bucket(self, bucket_name: str) -> None: ...
    def put_object(self, bucket_name: str, object_name: str, data: Any, length: int, content_type: str) -> Any: ...
    def get_object(self, bucket_name: str, object_name: str) -> Any: ...
    def remove_object(self, bucket_name: str, object_name: str) -> None: ...
    def stat_object(self, bucket_name: str, object_name: str) -> Any: ...
    def presigned_get_object(self, bucket_name: str, object_name: str, expires: Any) -> str: ...
    def presigned_put_object(self, bucket_name: str, object_name: str, expires: Any) -> str: ...


class MinioObjectStore:
    """Production object store backed by MinIO S3-compatible storage."""

    def __init__(self, client: MinioClientProtocol) -> None:
        self._client = client

    def ensure_bucket(self, bucket: str) -> None:
        if not self._client.bucket_exists(bucket):
            self._client.make_bucket(bucket)

    def upload(self, bucket: str, object_key: str, data: bytes, content_type: str) -> StoredFile:
        self.ensure_bucket(bucket)
        stream = BytesIO(data)
        self._client.put_object(bucket, object_key, stream, len(data), content_type)
        return StoredFile(
            file_id=f"file-{uuid4().hex[:12]}",
            bucket=bucket,
            object_key=object_key,
            content_type=content_type,
            size_bytes=len(data),
            created_at=time.time(),
        )

    def download(self, bucket: str, object_key: str) -> bytes:
        response = self._client.get_object(bucket, object_key)
        try:
            return response.read()
        finally:
            response.close()
            response.release_conn()

    def presigned_get_url(self, bucket: str, object_key: str, ttl_seconds: int) -> PresignedUrl:
        from datetime import timedelta

        url = self._client.presigned_get_object(bucket, object_key, expires=timedelta(seconds=ttl_seconds))
        return PresignedUrl(url=url, expires_at=time.time() + ttl_seconds, method="GET")

    def presigned_put_url(self, bucket: str, object_key: str, ttl_seconds: int) -> PresignedUrl:
        from datetime import timedelta

        url = self._client.presigned_put_object(bucket, object_key, expires=timedelta(seconds=ttl_seconds))
        return PresignedUrl(url=url, expires_at=time.time() + ttl_seconds, method="PUT")

    def delete(self, bucket: str, object_key: str) -> None:
        self._client.remove_object(bucket, object_key)

    def exists(self, bucket: str, object_key: str) -> bool:
        try:
            self._client.stat_object(bucket, object_key)
            return True
        except Exception:
            return False
