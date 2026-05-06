import unittest

from scripts.verify_pr_scope import ScopeDecision, evaluate_paths


class PrScopeContractTest(unittest.TestCase):
    def test_rejects_cursor_hook_state_files_from_product_prs(self) -> None:
        decision = evaluate_paths(
            [
                "backend/app/persistence/postgres.py",
                ".cursor/hooks/state/continual-learning.json",
            ]
        )

        self.assertEqual(decision.status, ScopeDecision.REJECTED)
        self.assertEqual(decision.rejected_paths, [".cursor/hooks/state/continual-learning.json"])

    def test_allows_product_runtime_files(self) -> None:
        decision = evaluate_paths(
            [
                "backend/app/cli.py",
                "backend/app/persistence/postgres.py",
                "backend/tests/test_cli_contracts.py",
                "README.md",
            ]
        )

        self.assertEqual(decision.status, ScopeDecision.ACCEPTED)
        self.assertEqual(decision.rejected_paths, [])


if __name__ == "__main__":
    unittest.main()
