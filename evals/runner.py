#!/usr/bin/env python3
"""EduAgent RAG evaluation runner.

Loads golden questions from ``evals/rag/golden_questions.json``,
runs them through the QA pipeline, and compares results against
quality-gate thresholds from ``evals/quality_gate_config.json``.

Exit codes:
    0 — all gates passed
    1 — one or more gates failed

Usage::

    python evals/runner.py                    # run with defaults
    python evals/runner.py --json             # JSON output for CI
    python evals/runner.py --threshold 0.6    # override confidence gate
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

# Ensure backend is importable
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from app.services.knowledge_service import KnowledgeService
from app.agents.qa_agent import QAAgent
from app.services.knowledge_gap_service import KnowledgeGapService


@dataclass
class QuestionResult:
    question_id: str
    course_id: str
    question: str
    answer: str
    confidence: float
    citation_count: int
    citation_coverage: float  # fraction of expected terms found
    expected_terms: list[str]
    found_terms: list[str]
    elapsed_ms: float
    passed: bool


@dataclass
class EvalReport:
    total_questions: int
    passed: int
    failed: int
    avg_confidence: float
    avg_citation_coverage: float
    avg_latency_ms: float
    gate_results: dict[str, Any] = field(default_factory=dict)
    details: list[QuestionResult] = field(default_factory=list)


def load_golden_questions(path: Path) -> list[dict[str, Any]]:
    with open(path) as f:
        return json.load(f)


def load_quality_gates(path: Path) -> dict[str, float]:
    with open(path) as f:
        return json.load(f)


def compute_citation_coverage(
    answer: str,
    citations: list[Any],
    expected_terms: list[str],
) -> tuple[float, list[str]]:
    """Check how many expected terms appear in the answer or citation text."""
    searchable = answer.lower()
    for citation in citations:
        if hasattr(citation, "title"):
            searchable += " " + citation.title.lower()
        if hasattr(citation, "chunk_id"):
            searchable += " " + citation.chunk_id.lower()

    found = [t for t in expected_terms if t.lower() in searchable]
    coverage = len(found) / max(len(expected_terms), 1)
    return coverage, found


def build_eval_knowledge_service() -> KnowledgeService:
    """Create a knowledge service seeded with representative documents."""
    ks = KnowledgeService()

    # Seed documents that cover the golden question topics
    ks.ingest_document(
        course_id="python-backend",
        title="FastAPI Dependency Injection",
        body=(
            "FastAPI dependency injection shares request-scoped services "
            "across route handlers. Use Depends() to declare dependencies. "
            "Path parameters and query parameters are declared in function "
            "signatures. Authentication middleware uses JWT tokens. "
            "Pydantic models validate request bodies automatically. "
            "Database connection pooling improves performance. "
            "Monorepo structures keep backend and frontend packages together."
        ),
    )
    ks.ingest_document(
        course_id="python-backend",
        title="REST API Best Practices",
        body=(
            "Error handling in REST APIs should use proper HTTP status codes. "
            "Rate limiting protects services from excessive request load. "
            "Async/await in Python web frameworks enables concurrent I/O. "
            "Database migrations with PostgreSQL track schema changes."
        ),
    )
    ks.ingest_document(
        course_id="data-structures",
        title="Fundamental Data Structures",
        body=(
            "Binary search has O(log n) time complexity on sorted arrays. "
            "A stack uses LIFO ordering while a queue uses FIFO ordering. "
            "Hash tables handle collisions through chaining or open addressing. "
            "DFS (depth-first search) explores depth-first while BFS (breadth-first search) "
            "explores breadth-first in graphs. "
            "Balanced binary trees maintain O(log n) height for efficient operations."
        ),
    )
    ks.ingest_document(
        course_id="software-engineering",
        title="Software Engineering Principles",
        body=(
            "SOLID principles guide object-oriented design: Single responsibility, "
            "Open-closed, Liskov substitution, Interface segregation, Dependency inversion. "
            "CI/CD automates integration and deployment pipelines. "
            "The observer pattern decouples event producers from consumers. "
            "Feature flags (toggles) enable safe production rollouts."
        ),
    )
    return ks


def run_evaluation(
    golden_path: Path,
    gates_path: Path,
    confidence_threshold: float | None = None,
) -> EvalReport:
    """Execute the full evaluation suite and return a report."""
    questions = load_golden_questions(golden_path)
    gates = load_quality_gates(gates_path)

    ks = build_eval_knowledge_service()
    qa = QAAgent(knowledge_service=ks, gap_service=KnowledgeGapService())

    results: list[QuestionResult] = []

    for q in questions:
        start = time.perf_counter()
        answer_result = qa.answer(
            question=q["question"],
            course_id=q["course_id"],
            conversation_id=f"eval-{q['id']}",
        )
        elapsed = (time.perf_counter() - start) * 1000

        coverage, found = compute_citation_coverage(
            answer=answer_result.answer,
            citations=answer_result.citations,
            expected_terms=q["expected_citation_terms"],
        )

        conf_gate = confidence_threshold or 0.5
        passed = answer_result.confidence >= conf_gate and coverage >= 0.3

        results.append(QuestionResult(
            question_id=q["id"],
            course_id=q["course_id"],
            question=q["question"],
            answer=answer_result.answer,
            confidence=answer_result.confidence,
            citation_count=len(answer_result.citations),
            citation_coverage=round(coverage, 3),
            expected_terms=q["expected_citation_terms"],
            found_terms=found,
            elapsed_ms=round(elapsed, 1),
            passed=passed,
        ))

    passed_count = sum(1 for r in results if r.passed)
    avg_conf = sum(r.confidence for r in results) / max(len(results), 1)
    avg_coverage = sum(r.citation_coverage for r in results) / max(len(results), 1)
    avg_latency = sum(r.elapsed_ms for r in results) / max(len(results), 1)

    # Evaluate quality gates
    gate_results = {
        "rag_citation_coverage": {
            "threshold": gates.get("rag_citation_coverage", 0.8),
            "actual": round(avg_coverage, 3),
            "passed": avg_coverage >= gates.get("rag_citation_coverage", 0.8),
        },
    }

    return EvalReport(
        total_questions=len(results),
        passed=passed_count,
        failed=len(results) - passed_count,
        avg_confidence=round(avg_conf, 3),
        avg_citation_coverage=round(avg_coverage, 3),
        avg_latency_ms=round(avg_latency, 1),
        gate_results=gate_results,
        details=results,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="EduAgent RAG Evaluation Runner")
    parser.add_argument("--json", action="store_true", help="Output as JSON")
    parser.add_argument("--threshold", type=float, default=None, help="Override confidence threshold")
    parser.add_argument(
        "--golden",
        type=str,
        default=str(Path(__file__).parent / "rag" / "golden_questions.json"),
        help="Path to golden questions JSON",
    )
    parser.add_argument(
        "--gates",
        type=str,
        default=str(Path(__file__).parent / "quality_gate_config.json"),
        help="Path to quality gate config JSON",
    )
    args = parser.parse_args()

    report = run_evaluation(
        golden_path=Path(args.golden),
        gates_path=Path(args.gates),
        confidence_threshold=args.threshold,
    )

    if args.json:
        output = {
            "total": report.total_questions,
            "passed": report.passed,
            "failed": report.failed,
            "avg_confidence": report.avg_confidence,
            "avg_citation_coverage": report.avg_citation_coverage,
            "avg_latency_ms": report.avg_latency_ms,
            "gate_results": report.gate_results,
            "details": [asdict(d) for d in report.details],
        }
        print(json.dumps(output, indent=2))
    else:
        print(f"\n{'='*60}")
        print(f"  EduAgent RAG Evaluation Report")
        print(f"{'='*60}")
        print(f"  Total questions:         {report.total_questions}")
        print(f"  Passed:                  {report.passed}")
        print(f"  Failed:                  {report.failed}")
        print(f"  Avg confidence:          {report.avg_confidence:.3f}")
        print(f"  Avg citation coverage:   {report.avg_citation_coverage:.3f}")
        print(f"  Avg latency:             {report.avg_latency_ms:.1f} ms")
        print(f"{'='*60}")

        print("\n  Quality Gates:")
        for gate_name, gate_info in report.gate_results.items():
            status = "✅ PASS" if gate_info["passed"] else "❌ FAIL"
            print(f"    {gate_name}: {gate_info['actual']:.3f} / {gate_info['threshold']:.3f}  {status}")

        print(f"\n  Details:")
        for r in report.details:
            status = "✅" if r.passed else "❌"
            print(f"    {status} [{r.question_id}] conf={r.confidence:.2f} "
                  f"cov={r.citation_coverage:.2f} "
                  f"({r.elapsed_ms:.0f}ms) {r.question[:50]}...")

        print()

    # Exit with failure code if any gate failed
    all_gates_passed = all(g["passed"] for g in report.gate_results.values())
    sys.exit(0 if all_gates_passed else 1)


if __name__ == "__main__":
    main()
