from __future__ import annotations

from typing import Any

from app.agents.grading_agent import GradingAgent
from app.agents.interview_agent import InterviewAgent
from app.agents.qa_agent import QAAgent
from app.agents.resume_agent import ResumeAgent
from app.domain.models import PipelineResult, PipelineStep, new_id


class PipelineOrchestrator:
    def __init__(
        self,
        resume_agent: ResumeAgent,
        interview_agent: InterviewAgent,
        qa_agent: QAAgent,
        grading_agent: GradingAgent,
    ) -> None:
        self._resume_agent = resume_agent
        self._interview_agent = interview_agent
        self._qa_agent = qa_agent
        self._grading_agent = grading_agent

    def run(self, intent: str, payload: dict[str, Any]) -> PipelineResult:
        lowered_intent = intent.lower()
        if "interview" in lowered_intent or "job" in lowered_intent:
            return self._run_interview_preparation(payload)
        if "code" in lowered_intent or "assignment" in lowered_intent:
            return self._run_code_coaching(payload)
        return self._run_question_answering(payload)

    def _run_interview_preparation(self, payload: dict[str, Any]) -> PipelineResult:
        resume_review = self._resume_agent.review_resume(
            resume_id=payload.get("resume_id", "resume-draft"),
            text=payload.get("resume_text", ""),
            target_role=payload.get("target_role", "Software Developer"),
        )
        interview = self._interview_agent.run_interview(
            interview_id=new_id("interview"),
            resume_summary=payload.get("resume_text", ""),
            target_role=payload.get("target_role", "Software Developer"),
        )
        return PipelineResult(
            pipeline_id=new_id("pipeline"),
            status="completed",
            steps=[
                PipelineStep(
                    name="resume_review",
                    status="completed",
                    output={"suggestion_count": len(resume_review.suggestions)},
                ),
                PipelineStep(
                    name="interview_simulation",
                    status="completed",
                    output={"question_count": len(interview.questions)},
                ),
            ],
        )

    def _run_code_coaching(self, payload: dict[str, Any]) -> PipelineResult:
        grading = self._grading_agent.grade_submission(
            submission_id=payload.get("submission_id", "submission-draft"),
            answers=payload.get("answers", {}),
            answer_key=payload.get("answer_key", {}),
            rubric=payload.get("rubric", {}),
        )
        answer = self._qa_agent.answer(
            question=payload.get("question", "Explain the related concept."),
            course_id=payload.get("course_id", "default-course"),
            conversation_id=new_id("conversation"),
        )
        return PipelineResult(
            pipeline_id=new_id("pipeline"),
            status="completed",
            steps=[
                PipelineStep(name="code_analysis", status="completed", output={"score": grading.score}),
                PipelineStep(
                    name="knowledge_explanation",
                    status="completed",
                    output={"confidence": answer.confidence},
                ),
            ],
        )

    def _run_question_answering(self, payload: dict[str, Any]) -> PipelineResult:
        answer = self._qa_agent.answer(
            question=payload.get("question", ""),
            course_id=payload.get("course_id", "default-course"),
            conversation_id=new_id("conversation"),
        )
        return PipelineResult(
            pipeline_id=new_id("pipeline"),
            status="completed",
            steps=[
                PipelineStep(name="question_answering", status="completed", output={"confidence": answer.confidence})
            ],
        )
