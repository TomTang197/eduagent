from __future__ import annotations

import operator
from typing import Annotated, Any, TypedDict

from langgraph.graph import END, START, StateGraph

from app.agents.grading_agent import GradingAgent
from app.agents.interview_agent import InterviewAgent
from app.agents.qa_agent import QAAgent
from app.agents.resume_agent import ResumeAgent
from app.domain.models import PipelineResult, PipelineStep, new_id


class PipelineState(TypedDict):
    intent: str
    payload: dict[str, Any]
    steps: Annotated[list[PipelineStep], operator.add]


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
        self._graph = self._build_graph()

    def _build_graph(self) -> Any:
        builder = StateGraph(PipelineState)

        def route_intent(state: PipelineState) -> str:
            intent = state.get("intent", "").lower()
            if "interview" in intent or "job" in intent:
                return "resume_review"
            if "code" in intent or "assignment" in intent:
                return "code_grade"
            return "basic_qa"

        def resume_review_node(state: PipelineState) -> dict[str, Any]:
            payload = state.get("payload", {})
            resume_review = self._resume_agent.review_resume(
                resume_id=payload.get("resume_id", "resume-draft"),
                text=payload.get("resume_text", ""),
                target_role=payload.get("target_role", "Software Developer"),
            )
            step = PipelineStep(
                name="resume_review",
                status="completed",
                output={"suggestion_count": len(resume_review.suggestions)}
            )
            return {"steps": [step]}

        def interview_sim_node(state: PipelineState) -> dict[str, Any]:
            payload = state.get("payload", {})
            interview = self._interview_agent.run_interview(
                interview_id=new_id("interview"),
                resume_summary=payload.get("resume_text", ""),
                target_role=payload.get("target_role", "Software Developer"),
            )
            step = PipelineStep(
                name="interview_simulation",
                status="completed",
                output={"question_count": len(interview.questions)}
            )
            return {"steps": [step]}

        def code_grade_node(state: PipelineState) -> dict[str, Any]:
            payload = state.get("payload", {})
            grading = self._grading_agent.grade_submission(
                submission_id=payload.get("submission_id", "submission-draft"),
                answers=payload.get("answers", {}),
                answer_key=payload.get("answer_key", {}),
                rubric=payload.get("rubric", {}),
            )
            step = PipelineStep(
                name="code_analysis",
                status="completed",
                output={"score": grading.score}
            )
            return {"steps": [step]}

        def code_qa_node(state: PipelineState) -> dict[str, Any]:
            payload = state.get("payload", {})
            answer = self._qa_agent.answer(
                question=payload.get("question", "Explain the related concept."),
                course_id=payload.get("course_id", "default-course"),
                conversation_id=new_id("conversation"),
            )
            step = PipelineStep(
                name="knowledge_explanation",
                status="completed",
                output={"confidence": answer.confidence}
            )
            return {"steps": [step]}

        def basic_qa_node(state: PipelineState) -> dict[str, Any]:
            payload = state.get("payload", {})
            answer = self._qa_agent.answer(
                question=payload.get("question", ""),
                course_id=payload.get("course_id", "default-course"),
                conversation_id=new_id("conversation"),
            )
            step = PipelineStep(
                name="question_answering",
                status="completed",
                output={"confidence": answer.confidence}
            )
            return {"steps": [step]}

        builder.add_node("resume_review", resume_review_node)
        builder.add_node("interview_sim", interview_sim_node)
        builder.add_node("code_grade", code_grade_node)
        builder.add_node("code_qa", code_qa_node)
        builder.add_node("basic_qa", basic_qa_node)

        builder.add_conditional_edges(START, route_intent)
        builder.add_edge("resume_review", "interview_sim")
        builder.add_edge("interview_sim", END)
        builder.add_edge("code_grade", "code_qa")
        builder.add_edge("code_qa", END)
        builder.add_edge("basic_qa", END)

        return builder.compile()

    def run(self, intent: str, payload: dict[str, Any]) -> PipelineResult:
        state = self._graph.invoke({
            "intent": intent,
            "payload": payload,
            "steps": [],
        })
        
        return PipelineResult(
            pipeline_id=new_id("pipeline"),
            status="completed",
            steps=state.get("steps", []),
        )
