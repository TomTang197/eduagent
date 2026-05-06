"""Contract tests for the object storage system.

Tests verify:
1. InMemoryObjectStore upload/download/delete/exists cycle
2. Presigned URL generation
3. File validation (size, type, blocked extensions)
4. Bucket policy enforcement
5. Virus scanner placeholder
"""

import unittest

from app.storage.object_store import (
    BLOCKED_EXTENSIONS,
    FileValidationError,
    InMemoryObjectStore,
    NoOpVirusScanner,
    validate_upload,
)


class InMemoryObjectStoreContractTest(unittest.TestCase):
    def setUp(self) -> None:
        self.store = InMemoryObjectStore()

    def test_upload_and_download(self) -> None:
        content = b"Sample resume content in PDF format."
        stored = self.store.upload(
            bucket="resumes",
            object_key="student-1/resume.pdf",
            data=content,
            content_type="application/pdf",
        )
        self.assertEqual(stored.bucket, "resumes")
        self.assertEqual(stored.size_bytes, len(content))
        self.assertTrue(stored.file_id.startswith("file-"))

        downloaded = self.store.download("resumes", "student-1/resume.pdf")
        self.assertEqual(downloaded, content)

    def test_exists_and_delete(self) -> None:
        self.store.upload("resumes", "to-delete.pdf", b"data", "application/pdf")
        self.assertTrue(self.store.exists("resumes", "to-delete.pdf"))

        self.store.delete("resumes", "to-delete.pdf")
        self.assertFalse(self.store.exists("resumes", "to-delete.pdf"))

    def test_download_nonexistent_raises(self) -> None:
        with self.assertRaises(FileNotFoundError):
            self.store.download("resumes", "nonexistent.pdf")

    def test_presigned_get_url(self) -> None:
        url = self.store.presigned_get_url("resumes", "test.pdf", ttl_seconds=300)
        self.assertIn("resumes", url.url)
        self.assertEqual(url.method, "GET")

    def test_presigned_put_url(self) -> None:
        url = self.store.presigned_put_url("resumes", "upload.pdf", ttl_seconds=600)
        self.assertIn("resumes", url.url)
        self.assertEqual(url.method, "PUT")


class FileValidationContractTest(unittest.TestCase):
    def test_valid_resume_upload(self) -> None:
        validate_upload(
            bucket="resumes",
            file_name="resume.pdf",
            size_bytes=500_000,
            content_type="application/pdf",
        )

    def test_blocked_extension_rejected(self) -> None:
        with self.assertRaises(FileValidationError) as ctx:
            validate_upload(
                bucket="resumes",
                file_name="malware.exe",
                size_bytes=100,
                content_type="application/pdf",
            )
        self.assertIn(".exe", str(ctx.exception))

    def test_oversized_file_rejected(self) -> None:
        with self.assertRaises(FileValidationError) as ctx:
            validate_upload(
                bucket="resumes",
                file_name="huge.pdf",
                size_bytes=100 * 1024 * 1024,
                content_type="application/pdf",
            )
        self.assertIn("maximum size", str(ctx.exception))

    def test_wrong_content_type_rejected(self) -> None:
        with self.assertRaises(FileValidationError) as ctx:
            validate_upload(
                bucket="resumes",
                file_name="image.jpg",
                size_bytes=500_000,
                content_type="image/jpeg",
            )
        self.assertIn("not allowed", str(ctx.exception))

    def test_unknown_bucket_rejected(self) -> None:
        with self.assertRaises(FileValidationError) as ctx:
            validate_upload(
                bucket="nonexistent-bucket",
                file_name="test.pdf",
                size_bytes=100,
                content_type="application/pdf",
            )
        self.assertIn("Unknown bucket", str(ctx.exception))

    def test_all_blocked_extensions(self) -> None:
        for ext in BLOCKED_EXTENSIONS:
            with self.assertRaises(FileValidationError):
                validate_upload(
                    bucket="resumes",
                    file_name=f"file{ext}",
                    size_bytes=100,
                    content_type="application/pdf",
                )


class VirusScannerContractTest(unittest.TestCase):
    def test_noop_scanner_returns_clean(self) -> None:
        scanner = NoOpVirusScanner()
        result = scanner.scan(b"safe file content")
        self.assertTrue(result.clean)
        self.assertIn("no-op", result.details)


if __name__ == "__main__":
    unittest.main()
