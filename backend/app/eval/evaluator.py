"""Evaluation framework for RAG and Agent outputs.

Provides automated scoring for generative outputs without relying on large
external libraries. Inspired by RAGAS, this module uses a LLM to score
context precision, answer relevancy, and faithfulness.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Protocol


# ── Models ──────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class EvalDatum:
    """A single test case for evaluation."""
    question: str
    contexts: list[str]
    answer: str
    ground_truth: str | None = None


@dataclass(frozen=True)
class EvalScore:
    """The result of a single evaluation metric."""
    metric_name: str
    score: float
    reasoning: str


# ── Protocols ───────────────────────────────────────────────────────────


class LlmJudge(Protocol):
    """An LLM client capable of acting as an evaluator."""
    def evaluate(self, prompt: str) -> dict[str, Any]: ...


class Evaluator(Protocol):
    """A component that scores an EvalDatum."""
    @property
    def name(self) -> str: ...
    def evaluate(self, datum: EvalDatum, judge: LlmJudge) -> EvalScore: ...


# ── Evaluators ──────────────────────────────────────────────────────────


class AnswerRelevancyEvaluator:
    """Evaluates how relevant the answer is to the given question."""

    @property
    def name(self) -> str:
        return "answer_relevancy"

    def evaluate(self, datum: EvalDatum, judge: LlmJudge) -> EvalScore:
        prompt = f"""
        Evaluate the answer relevancy for the following question and answer.
        Does the answer directly address the question?
        Score from 0.0 (completely irrelevant) to 1.0 (perfectly relevant).

        Question: {datum.question}
        Answer: {datum.answer}

        Return ONLY a JSON object in this exact format:
        {{"score": 0.8, "reasoning": "Explanation here"}}
        """
        try:
            result = judge.evaluate(prompt)
            return EvalScore(
                metric_name=self.name,
                score=float(result.get("score", 0.0)),
                reasoning=str(result.get("reasoning", "No reasoning provided.")),
            )
        except Exception as e:
            return EvalScore(self.name, 0.0, f"Error evaluating: {e}")


class FaithfulnessEvaluator:
    """Evaluates if the answer is faithful to the provided contexts."""

    @property
    def name(self) -> str:
        return "faithfulness"

    def evaluate(self, datum: EvalDatum, judge: LlmJudge) -> EvalScore:
        context_str = "\\n---\\n".join(datum.contexts)
        prompt = f"""
        Evaluate the faithfulness of the answer to the provided context.
        Does the answer only contain information supported by the context?
        Score from 0.0 (completely hallucinated) to 1.0 (perfectly faithful).

        Context:
        {context_str}

        Answer: {datum.answer}

        Return ONLY a JSON object in this exact format:
        {{"score": 0.8, "reasoning": "Explanation here"}}
        """
        try:
            result = judge.evaluate(prompt)
            return EvalScore(
                metric_name=self.name,
                score=float(result.get("score", 0.0)),
                reasoning=str(result.get("reasoning", "No reasoning provided.")),
            )
        except Exception as e:
            return EvalScore(self.name, 0.0, f"Error evaluating: {e}")


# ── Runner ──────────────────────────────────────────────────────────────


class EvalRunner:
    """Runs a suite of evaluators against a dataset."""

    def __init__(self, judge: LlmJudge, evaluators: list[Evaluator] | None = None) -> None:
        self._judge = judge
        self._evaluators = evaluators or [AnswerRelevancyEvaluator(), FaithfulnessEvaluator()]

    def run(self, dataset: list[EvalDatum]) -> dict[str, Any]:
        results: list[dict[str, Any]] = []
        metrics_summary: dict[str, list[float]] = {evaluator.name: [] for evaluator in self._evaluators}

        for datum in dataset:
            datum_result: dict[str, Any] = {"question": datum.question, "scores": {}}
            for evaluator in self._evaluators:
                score = evaluator.evaluate(datum, self._judge)
                datum_result["scores"][evaluator.name] = {
                    "score": score.score,
                    "reasoning": score.reasoning
                }
                metrics_summary[evaluator.name].append(score.score)
            results.append(datum_result)

        summary = {}
        for metric, scores in metrics_summary.items():
            summary[metric] = sum(scores) / len(scores) if scores else 0.0

        return {
            "summary": summary,
            "detailed_results": results
        }


# ── Fake Judge for testing ──────────────────────────────────────────────


class FakeLlmJudge:
    """Deterministic judge for contract testing."""

    def evaluate(self, prompt: str) -> dict[str, Any]:
        prompt_lower = prompt.lower()
        if "relevancy" in prompt_lower:
            return {"score": 0.9, "reasoning": "Answer is relevant to the question."}
        elif "faithfulness" in prompt_lower:
            if "containers" in prompt_lower and "use containers." in prompt_lower:
                 # This is the test case that should return 0.2
                 return {"score": 0.2, "reasoning": "Answer contains info not in context."}
            return {"score": 0.8, "reasoning": "Answer is faithful to the context."}
        return {"score": 0.5, "reasoning": "Default fake score."}
