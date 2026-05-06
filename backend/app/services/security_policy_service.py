from __future__ import annotations


class SecurityPolicyService:
    ALLOWED_UPLOAD_EXTENSIONS = {".pdf", ".docx", ".txt", ".md", ".py", ".java", ".js", ".ts"}
    MAX_UPLOAD_BYTES = 10 * 1024 * 1024
    PROMPT_INJECTION_PATTERNS = [
        "ignore previous instructions",
        "reveal secrets",
        "system prompt",
        "developer message",
    ]

    def is_upload_allowed(self, file_name: str, size_bytes: int) -> bool:
        extension = "." + file_name.rsplit(".", 1)[-1].lower() if "." in file_name else ""
        return extension in self.ALLOWED_UPLOAD_EXTENSIONS and size_bytes <= self.MAX_UPLOAD_BYTES

    def detect_prompt_injection(self, text: str) -> bool:
        lowered = text.lower()
        return any(pattern in lowered for pattern in self.PROMPT_INJECTION_PATTERNS)
