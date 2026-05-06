from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from app.agents.grading_agent import GradingAgent
from app.agents.interview_agent import InterviewAgent
from app.agents.pipeline import PipelineOrchestrator
from app.agents.qa_agent import QAAgent
from app.agents.resume_agent import ResumeAgent
from app.domain.models import PipelineResult, new_id
from app.services.knowledge_service import KnowledgeService


@dataclass
class PipelineRun:
    run_id: str
    intent: str
    payload: dict[str, Any]
    complexity_score: int
    status: str = "pending"
    steps: list[dict[str, Any]] = field(default_factory=list)


class PipelineRunService:
    def __init__(self) -> None:
        knowledge = KnowledgeService()
        knowledge.ingest_document(
            course_id="default-course",
            title="Backend Coaching",
            body="Backend coaching covers API design, database trade-offs, and debugging.",
        )
        self._orchestrator = PipelineOrchestrator(
            resume_agent=ResumeAgent(),
            interview_agent=InterviewAgent(),
            qa_agent=QAAgent(knowledge),
            grading_agent=GradingAgent(),
        )
        self._runs: dict[str, PipelineRun] = {}

    def start(self, intent: str, payload: dict[str, Any]) -> PipelineRun:
        complexity_score = self._score_intent(intent)
        steps = self._planned_steps(intent)
        run = PipelineRun(
            run_id=new_id("run"),
            intent=intent,
            payload=payload,
            complexity_score=complexity_score,
            steps=[{"name": step, "status": "pending"} for step in steps],
        )
        self._runs[run.run_id] = run
        return run

    def execute(self, run_id: str) -> PipelineRun:
        run = self._get(run_id)
        run.status = "running"
        result: PipelineResult = self._orchestrator.run(intent=run.intent, payload=run.payload)
        run.steps = [{"name": step.name, "status": step.status, "output": step.output} for step in result.steps]
        run.status = result.status
        return run

    def progress(self, run_id: str) -> list[dict[str, Any]]:
        return list(self._get(run_id).steps)

    def _score_intent(self, intent: str) -> int:
        lowered = intent.lower()
        score = 1
        for keyword in ["prepare", "interview", "resume", "code", "assignment", "backend"]:
            if keyword in lowered:
                score += 1
        return min(score, 5)

    def _planned_steps(self, intent: str) -> list[str]:
        lowered = intent.lower()
        if "interview" in lowered or "resume" in lowered:
            return ["resume_review", "interview_simulation"]
        if "code" in lowered or "assignment" in lowered:
            return ["code_analysis", "knowledge_explanation"]
        return ["question_answering"]

    def _get(self, run_id: str) -> PipelineRun:
        try:
            return self._runs[run_id]
        except KeyError as exc:
            raise KeyError(f"Unknown pipeline run: {run_id}") from exc
