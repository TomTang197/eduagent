from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CodeExecutionResult:
    question_id: str
    passed: bool
    output: str


class Judge0Service:
    def run(self, question_id: str, source_code: str, expected_output: str) -> CodeExecutionResult:
        output = self._simulate_output(source_code)
        return CodeExecutionResult(
            question_id=question_id,
            passed=expected_output in output,
            output=output,
        )

    def _simulate_output(self, source_code: str) -> str:
        if "print" in source_code and "ok" in source_code:
            return "ok"
        return "execution_completed"
