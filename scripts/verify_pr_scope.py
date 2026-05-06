from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
import sys


class ScopeDecision(StrEnum):
    ACCEPTED = "accepted"
    REJECTED = "rejected"


FORBIDDEN_PATH_PREFIXES = (
    ".cursor/hooks/state/",
    ".cursor/agent-transcripts/",
)


@dataclass(frozen=True)
class ScopeEvaluation:
    status: ScopeDecision
    rejected_paths: list[str]


def evaluate_paths(paths: list[str]) -> ScopeEvaluation:
    rejected_paths = [
        path
        for path in paths
        if any(path.startswith(prefix) for prefix in FORBIDDEN_PATH_PREFIXES)
    ]
    status = ScopeDecision.REJECTED if rejected_paths else ScopeDecision.ACCEPTED
    return ScopeEvaluation(status=status, rejected_paths=rejected_paths)


def main(argv: list[str]) -> int:
    decision = evaluate_paths(argv)
    if decision.status == ScopeDecision.ACCEPTED:
        print("PR scope check passed")
        return 0

    print("PR scope check failed. Remove local state files from this PR:")
    for path in decision.rejected_paths:
        print(f"- {path}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
