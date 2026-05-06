from __future__ import annotations

from dataclasses import dataclass, field

from app.agents.interview_agent import InterviewAgent
from app.domain.models import new_id


@dataclass
class InterviewSession:
    session_id: str
    student_id: str
    target_role: str
    resume_summary: str
    state: str = "intro"
    asked_questions: list[str] = field(default_factory=list)
    answers: list[tuple[str, str]] = field(default_factory=list)


@dataclass(frozen=True)
class InterviewReport:
    session_id: str
    status: str
    scores: dict[str, float]
    recommendations: list[str]


class InterviewSessionService:
    QUESTION_BANK = [
        "What makes you a strong fit for this backend role?",
        "Explain a backend design decision from your strongest project.",
        "How would you debug a slow API endpoint in production?",
    ]

    def __init__(self, agent: InterviewAgent | None = None) -> None:
        self._agent = agent or InterviewAgent()
        self._sessions: dict[str, InterviewSession] = {}

    def start(self, student_id: str, target_role: str, resume_summary: str) -> InterviewSession:
        session = InterviewSession(
            session_id=new_id("interview"),
            student_id=student_id,
            target_role=target_role,
            resume_summary=resume_summary,
        )
        self._sessions[session.session_id] = session
        return session

    def next_question(self, session_id: str) -> str:
        session = self._get(session_id)
        for question in self.QUESTION_BANK:
            if question not in session.asked_questions:
                session.asked_questions.append(question)
                session.state = "technical" if len(session.asked_questions) == 1 else "project"
                return question
        return "Summarize your improvement plan for the next interview."

    def answer(self, session_id: str, question: str, answer: str) -> None:
        session = self._get(session_id)
        session.answers.append((question, answer))

    def replay(self, session_id: str) -> list[tuple[str, str]]:
        return list(self._get(session_id).answers)

    def complete(self, session_id: str) -> InterviewReport:
        session = self._get(session_id)
        result = self._agent.run_interview(
            interview_id=session.session_id,
            resume_summary=session.resume_summary,
            target_role=session.target_role,
        )
        session.state = "report"
        return InterviewReport(
            session_id=session.session_id,
            status="completed",
            scores=result.scores,
            recommendations=result.recommendations,
        )

    def _get(self, session_id: str) -> InterviewSession:
        try:
            return self._sessions[session_id]
        except KeyError as exc:
            raise KeyError(f"Unknown interview session: {session_id}") from exc
