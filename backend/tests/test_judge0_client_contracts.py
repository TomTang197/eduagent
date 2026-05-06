"""Contract tests for Judge0 REST client.

Tests verify:
1. Language ID resolution (names, aliases, numeric IDs)
2. FakeJudge0Client execution simulation
3. Pass/fail determination
4. Resource limits model
5. Unknown language rejection
"""

import unittest

from app.services.judge0_client import (
    DEFAULT_LIMITS,
    FakeJudge0Client,
    ResourceLimits,
    resolve_language_id,
)


class LanguageResolutionContractTest(unittest.TestCase):
    def test_resolve_by_name(self) -> None:
        self.assertEqual(resolve_language_id("python"), 71)
        self.assertEqual(resolve_language_id("java"), 62)
        self.assertEqual(resolve_language_id("cpp"), 54)
        self.assertEqual(resolve_language_id("javascript"), 63)

    def test_resolve_by_alias(self) -> None:
        self.assertEqual(resolve_language_id("py"), 71)
        self.assertEqual(resolve_language_id("js"), 63)
        self.assertEqual(resolve_language_id("ts"), 74)
        self.assertEqual(resolve_language_id("golang"), 60)
        self.assertEqual(resolve_language_id("rs"), 73)

    def test_resolve_by_numeric_id(self) -> None:
        self.assertEqual(resolve_language_id("71"), 71)
        self.assertEqual(resolve_language_id("62"), 62)

    def test_unknown_language_raises(self) -> None:
        with self.assertRaises(ValueError):
            resolve_language_id("cobol")

    def test_case_insensitive(self) -> None:
        self.assertEqual(resolve_language_id("Python"), 71)
        self.assertEqual(resolve_language_id("JAVA"), 62)


class FakeJudge0ClientContractTest(unittest.TestCase):
    def setUp(self) -> None:
        self.client = FakeJudge0Client()

    def test_passing_submission(self) -> None:
        result = self.client.execute(
            question_id="q1",
            source_code="print('hello world')",
            language="python",
            expected_output="hello world",
        )
        self.assertTrue(result.passed)
        self.assertEqual(result.status_id, 3)
        self.assertEqual(result.status_description, "Accepted")
        self.assertIn("hello world", result.stdout)

    def test_failing_submission(self) -> None:
        result = self.client.execute(
            question_id="q2",
            source_code="print('wrong answer')",
            language="python",
            expected_output="correct answer",
        )
        self.assertFalse(result.passed)
        self.assertEqual(result.status_id, 4)

    def test_no_expected_output_always_passes(self) -> None:
        result = self.client.execute(
            question_id="q3",
            source_code="x = 42",
            language="python",
        )
        self.assertTrue(result.passed)

    def test_multiple_languages(self) -> None:
        for lang in ["python", "java", "cpp", "javascript", "go", "rust"]:
            result = self.client.execute(
                question_id=f"q-{lang}",
                source_code="print('ok')",
                language=lang,
                expected_output="ok",
            )
            self.assertTrue(result.passed, f"Failed for language: {lang}")

    def test_resource_limits(self) -> None:
        limits = ResourceLimits(cpu_time_limit=2.0, memory_limit=64_000)
        result = self.client.execute(
            question_id="q-limits",
            source_code="print('ok')",
            language="python",
            expected_output="ok",
            limits=limits,
        )
        self.assertTrue(result.passed)

    def test_execution_metadata(self) -> None:
        result = self.client.execute(
            question_id="q-meta",
            source_code="print('test')",
            language="python",
            expected_output="test",
        )
        self.assertIsNotNone(result.time_seconds)
        self.assertIsNotNone(result.memory_kb)
        self.assertEqual(result.stderr, "")
        self.assertEqual(result.compile_output, "")


class ResourceLimitsContractTest(unittest.TestCase):
    def test_default_limits(self) -> None:
        limits = DEFAULT_LIMITS
        self.assertEqual(limits.cpu_time_limit, 5.0)
        self.assertEqual(limits.memory_limit, 128_000)

    def test_to_dict(self) -> None:
        d = DEFAULT_LIMITS.to_dict()
        self.assertIn("cpu_time_limit", d)
        self.assertIn("memory_limit", d)
        self.assertEqual(len(d), 5)


if __name__ == "__main__":
    unittest.main()
