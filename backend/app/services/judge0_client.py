"""Production Judge0 REST client for code execution and grading.

Handles submission, polling, language mapping, resource limits, and errors.
FakeJudge0Client provides deterministic testing without a live Judge0.
"""

from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass
from enum import IntEnum
from typing import Any, Protocol
from urllib import request


class Language(IntEnum):
    PYTHON_3 = 71
    JAVA = 62
    CPP_17 = 54
    C = 50
    JAVASCRIPT = 63
    TYPESCRIPT = 74
    GO = 60
    RUST = 73
    RUBY = 72
    BASH = 46


LANGUAGE_ALIASES: dict[str, Language] = {
    "python": Language.PYTHON_3, "python3": Language.PYTHON_3, "py": Language.PYTHON_3,
    "java": Language.JAVA, "cpp": Language.CPP_17, "c++": Language.CPP_17, "c": Language.C,
    "javascript": Language.JAVASCRIPT, "js": Language.JAVASCRIPT,
    "typescript": Language.TYPESCRIPT, "ts": Language.TYPESCRIPT,
    "go": Language.GO, "golang": Language.GO, "rust": Language.RUST, "rs": Language.RUST,
    "ruby": Language.RUBY, "rb": Language.RUBY, "bash": Language.BASH, "sh": Language.BASH,
}


def resolve_language_id(language: str) -> int:
    key = language.lower().strip()
    if key in LANGUAGE_ALIASES:
        return LANGUAGE_ALIASES[key].value
    try:
        return int(key)
    except ValueError:
        raise ValueError(f"Unknown language: {language}")


@dataclass(frozen=True)
class ResourceLimits:
    cpu_time_limit: float = 5.0
    wall_time_limit: float = 15.0
    memory_limit: int = 128_000
    stack_limit: int = 64_000
    max_file_size: int = 1_024

    def to_dict(self) -> dict[str, Any]:
        return {
            "cpu_time_limit": self.cpu_time_limit,
            "wall_time_limit": self.wall_time_limit,
            "memory_limit": self.memory_limit,
            "stack_limit": self.stack_limit,
            "max_file_size": self.max_file_size,
        }


DEFAULT_LIMITS = ResourceLimits()


@dataclass(frozen=True)
class ExecutionResult:
    question_id: str
    passed: bool
    status_id: int
    status_description: str
    stdout: str
    stderr: str
    compile_output: str
    time_seconds: float | None
    memory_kb: int | None


class Judge0Transport(Protocol):
    def post_json(self, url: str, headers: dict[str, str], payload: dict[str, Any]) -> dict[str, Any]: ...
    def get_json(self, url: str, headers: dict[str, str]) -> dict[str, Any]: ...


class Judge0Client:
    def __init__(self, base_url: str = "http://localhost:2358", transport: Judge0Transport | None = None) -> None:
        self._base_url = base_url.rstrip("/")
        self._transport = transport

    def execute(self, question_id: str, source_code: str, language: str,
                expected_output: str = "", stdin: str = "", limits: ResourceLimits = DEFAULT_LIMITS) -> ExecutionResult:
        language_id = resolve_language_id(language)
        payload: dict[str, Any] = {"source_code": source_code, "language_id": language_id, "stdin": stdin, **limits.to_dict()}
        if expected_output:
            payload["expected_output"] = expected_output
        assert self._transport is not None
        resp = self._transport.post_json(f"{self._base_url}/submissions?base64_encoded=false&wait=false",
                                         {"Content-Type": "application/json"}, payload)
        token = str(resp.get("token", ""))
        for _ in range(60):
            r = self._transport.get_json(f"{self._base_url}/submissions/{token}?base64_encoded=false&fields=*",
                                         {"Content-Type": "application/json"})
            sid = int(r.get("status", {}).get("id", 1))
            if sid >= 3:
                stdout = str(r.get("stdout", "") or "")
                passed = sid == 3 if not expected_output else expected_output.strip() in stdout.strip()
                return ExecutionResult(question_id=question_id, passed=passed, status_id=sid,
                    status_description=str(r.get("status", {}).get("description", "")),
                    stdout=stdout, stderr=str(r.get("stderr", "") or ""),
                    compile_output=str(r.get("compile_output", "") or ""),
                    time_seconds=float(r["time"]) if r.get("time") else None,
                    memory_kb=int(r["memory"]) if r.get("memory") else None)
            time.sleep(0.5)
        return ExecutionResult(question_id=question_id, passed=False, status_id=0,
            status_description="Polling timeout", stdout="", stderr="timeout",
            compile_output="", time_seconds=None, memory_kb=None)


class FakeJudge0Client:
    def execute(self, question_id: str, source_code: str, language: str,
                expected_output: str = "", stdin: str = "", limits: ResourceLimits = DEFAULT_LIMITS) -> ExecutionResult:
        resolve_language_id(language)
        matches = re.findall(r"""print\s*\(\s*['"](.+?)['"]\s*\)""", source_code)
        stdout = "\n".join(matches) if matches else ("output" if "print" in source_code else "execution_completed")
        passed = expected_output.strip() in stdout.strip() if expected_output else True
        return ExecutionResult(question_id=question_id, passed=passed,
            status_id=3 if passed else 4, status_description="Accepted" if passed else "Wrong Answer",
            stdout=stdout, stderr="", compile_output="", time_seconds=0.01, memory_kb=1024)
