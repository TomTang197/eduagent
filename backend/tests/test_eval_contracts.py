"""Contract tests for the evaluation framework.

Tests verify:
1. Individual evaluators (AnswerRelevancy, Faithfulness) return valid scores.
2. EvalRunner aggregates scores correctly across a dataset.
3. FakeLlmJudge behaves deterministically.
"""

import unittest

from app.eval.evaluator import (
    AnswerRelevancyEvaluator,
    EvalDatum,
    EvalRunner,
    FaithfulnessEvaluator,
    FakeLlmJudge,
)


class EvaluatorContractTest(unittest.TestCase):
    def setUp(self) -> None:
        self.judge = FakeLlmJudge()
        self.datum = EvalDatum(
            question="What is FastAPI?",
            contexts=["FastAPI is a modern, fast web framework for building APIs."],
            answer="FastAPI is a web framework for APIs."
        )

    def test_answer_relevancy_evaluator(self) -> None:
        evaluator = AnswerRelevancyEvaluator()
        result = evaluator.evaluate(self.datum, self.judge)
        
        self.assertEqual(result.metric_name, "answer_relevancy")
        self.assertGreaterEqual(result.score, 0.0)
        self.assertLessEqual(result.score, 1.0)
        self.assertIn("relevant", result.reasoning.lower())

    def test_faithfulness_evaluator(self) -> None:
        evaluator = FaithfulnessEvaluator()
        result = evaluator.evaluate(self.datum, self.judge)
        
        self.assertEqual(result.metric_name, "faithfulness")
        self.assertGreaterEqual(result.score, 0.0)
        self.assertLessEqual(result.score, 1.0)
        self.assertIn("faithful", result.reasoning.lower())

    def test_eval_runner_aggregation(self) -> None:
        dataset = [
            self.datum,
            EvalDatum(
                question="How do I use Docker?",
                contexts=["Docker uses containers to deploy applications."],
                answer="You use containers."
            )
        ]
        
        runner = EvalRunner(self.judge, [AnswerRelevancyEvaluator(), FaithfulnessEvaluator()])
        report = runner.run(dataset)
        
        self.assertIn("summary", report)
        self.assertIn("detailed_results", report)
        
        self.assertEqual(len(report["detailed_results"]), 2)
        
        # Summary should contain our registered metrics
        self.assertIn("answer_relevancy", report["summary"])
        self.assertIn("faithfulness", report["summary"])
        
        # FakeLlmJudge returns 0.9 for relevancy and average of 0.8 and 0.2 for faithfulness
        self.assertEqual(report["summary"]["answer_relevancy"], 0.9)
        self.assertEqual(report["summary"]["faithfulness"], 0.5)


if __name__ == "__main__":
    unittest.main()
