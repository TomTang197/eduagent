from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIRED_PATHS = [
    "docs/prd.md",
    "docs/acceptance-criteria.md",
    "docs/non-functional-requirements.md",
    "docs/architecture.md",
    "docs/security.md",
    "docs/runbook.md",
    "backend/app/core/rbac.py",
    "backend/app/services/audit_service.py",
    "backend/app/services/file_access_service.py",
    "backend/app/services/knowledge_service.py",
    "backend/app/agents/qa_agent.py",
    "backend/app/agents/grading_agent.py",
    "backend/app/agents/resume_agent.py",
    "backend/app/agents/interview_agent.py",
    "backend/app/agents/pipeline.py",
    "backend/app/evals/quality_metrics.py",
    "backend/app/services/auth_service.py",
    "backend/app/services/grading_review_service.py",
    "backend/app/services/interview_session_service.py",
    "backend/app/services/observability_service.py",
    "backend/app/services/pipeline_run_service.py",
    "backend/app/services/security_policy_service.py",
    "backend/app/cli.py",
    "backend/app/persistence/postgres.py",
    "backend/app/persistence/seed.py",
    "scripts/verify_pr_scope.py",
    "frontend/src/views/StudentView.vue",
    "frontend/src/views/TeacherView.vue",
    "frontend/src/views/AdminView.vue",
    "docker-compose.yml",
    ".github/workflows/ci.yml",
]


def main() -> int:
    missing = [path for path in REQUIRED_PATHS if not (ROOT / path).exists()]
    if missing:
        print("Missing required project assets:")
        for path in missing:
            print(f"- {path}")
        return 1
    print("Project asset verification passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
