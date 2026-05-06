from __future__ import annotations

from app.api.container import ApplicationServices
from app.api.schemas import (
    CitationResponse,
    GradingSubmissionRequest,
    GradingSubmissionResponse,
    InterviewStartRequest,
    InterviewStartResponse,
    JobStatusResponse,
    JobSubmitRequest,
    JobSubmitResponse,
    KnowledgeDocumentRequest,
    KnowledgeDocumentResponse,
    LoginRequest,
    LoginResponse,
    PipelineRunRequest,
    PipelineRunResponse,
    QuestionRequest,
    QuestionResponse,
    ResumeDimensionResponse,
    ResumeReviewRequest,
    ResumeReviewResponse,
    ResumeSuggestionResponse,
    RouteManifestItem,
)


class EduAgentApi:
    def __init__(self, services: ApplicationServices) -> None:
        self._services = services

    def route_manifest(self) -> list[RouteManifestItem]:
        return [
            RouteManifestItem(method="GET", path="/health", name="health"),
            RouteManifestItem(method="POST", path="/auth/login", name="login"),
            RouteManifestItem(method="POST", path="/knowledge/documents", name="register_knowledge_document"),
            RouteManifestItem(method="POST", path="/qa/answer", name="answer_question"),
            RouteManifestItem(method="POST", path="/grading/submissions", name="grade_submission"),
            RouteManifestItem(method="POST", path="/resumes/reviews", name="review_resume"),
            RouteManifestItem(method="POST", path="/interviews", name="start_interview"),
            RouteManifestItem(method="POST", path="/pipelines/run", name="run_pipeline"),
            RouteManifestItem(method="POST", path="/jobs", name="submit_job"),
            RouteManifestItem(method="GET", path="/jobs/{job_id}", name="job_status"),
        ]

    def login(self, request: LoginRequest) -> LoginResponse:
        session = self._services.auth.login(email=request.email, password=request.password)
        return LoginResponse(
            user_id=session.user.user_id,
            role=session.user.role.value,
            access_token=session.access_token,
            refresh_token=session.refresh_token,
            permissions=sorted(permission.value for permission in session.permissions),
        )

    def answer_question(self, request: QuestionRequest) -> QuestionResponse:
        result = self._services.qa_agent.answer(
            question=request.question,
            course_id=request.course_id,
            conversation_id=request.conversation_id,
        )
        return QuestionResponse(
            answer=result.answer,
            confidence=result.confidence,
            low_confidence=result.low_confidence,
            citations=[
                CitationResponse(
                    document_id=citation.document_id,
                    chunk_id=citation.chunk_id,
                    title=citation.title,
                    score=citation.score,
                )
                for citation in result.citations
            ],
            trace=result.trace,
        )

    def register_knowledge_document(self, request: KnowledgeDocumentRequest) -> KnowledgeDocumentResponse:
        document = self._services.knowledge.ingest_document(
            course_id=request.course_id,
            title=request.title,
            body=request.body,
        )
        self._services.qa_agent.refresh_knowledge_index()
        return KnowledgeDocumentResponse(
            document_id=document.document_id,
            course_id=document.course_id,
            title=document.title,
            chunk_count=len(document.chunks),
        )

    def grade_submission(self, request: GradingSubmissionRequest) -> GradingSubmissionResponse:
        result = self._services.grading_agent.grade_submission(
            submission_id=request.submission_id,
            answers=request.answers,
            answer_key=request.answer_key,
            rubric=request.rubric,
            code_tests=request.code_tests,
        )
        return GradingSubmissionResponse(
            submission_id=result.submission_id,
            score=result.score,
            max_score=result.max_score,
            status=result.status,
            feedback=result.feedback,
            weak_points=result.weak_points,
        )

    def review_resume(self, request: ResumeReviewRequest) -> ResumeReviewResponse:
        result = self._services.resume_agent.review_resume(
            resume_id=request.resume_id,
            text=request.text,
            target_role=request.target_role,
        )
        return ResumeReviewResponse(
            resume_id=result.resume_id,
            target_role=result.target_role,
            dimensions=[
                ResumeDimensionResponse(
                    name=dimension.name,
                    score=dimension.score,
                    evidence=dimension.evidence,
                )
                for dimension in result.dimensions
            ],
            suggestions=[
                ResumeSuggestionResponse(
                    priority=suggestion.priority,
                    source_excerpt=suggestion.source_excerpt,
                    recommendation=suggestion.recommendation,
                )
                for suggestion in result.suggestions
            ],
        )

    def start_interview(self, request: InterviewStartRequest) -> InterviewStartResponse:
        session = self._services.interview_sessions.start(
            student_id=request.student_id,
            target_role=request.target_role,
            resume_summary=request.resume_summary,
        )
        first_question = self._services.interview_sessions.next_question(session.session_id)
        return InterviewStartResponse(
            session_id=session.session_id,
            status="started",
            first_question=first_question,
        )

    def run_pipeline(self, request: PipelineRunRequest) -> PipelineRunResponse:
        run = self._services.pipeline_runs.start(intent=request.intent, payload=request.payload)
        completed = self._services.pipeline_runs.execute(run.run_id)
        return PipelineRunResponse(
            run_id=completed.run_id,
            status=completed.status,
            complexity_score=completed.complexity_score,
            steps=completed.steps,
        )

    def submit_job(self, request: JobSubmitRequest) -> JobSubmitResponse:
        job = self._services.broker.enqueue(
            task_name=request.task_name,
            payload=request.payload,
            max_retries=request.max_retries,
        )
        return JobSubmitResponse(job_id=job.job_id, status=job.status.value)

    def job_status(self, job_id: str) -> JobStatusResponse:
        job = self._services.broker.get_job(job_id)
        if job is None:
            raise KeyError(f"Unknown job: {job_id}")
        return JobStatusResponse(
            job_id=job.job_id,
            task_name=job.task_name,
            status=job.status.value,
            result=job.result,
            error=job.error,
            attempts=job.attempts,
        )
