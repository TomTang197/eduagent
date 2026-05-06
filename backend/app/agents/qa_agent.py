from __future__ import annotations

from collections.abc import Iterator
from typing import Any, Protocol

from app.domain.models import AgentAnswer
from app.services.conversation_memory import ConversationMemory
from app.services.knowledge_gap_service import KnowledgeGapService
from app.services.knowledge_service import KnowledgeService


class RagAnswerPipeline(Protocol):
    def answer(self, question: str, course_id: str, limit: int = 3) -> Any:
        pass


class QAAgent:
    def __init__(
        self,
        knowledge_service: KnowledgeService,
        gap_service: KnowledgeGapService | None = None,
        memory: ConversationMemory | None = None,
        rag_pipeline: RagAnswerPipeline | None = None,
    ) -> None:
        self._knowledge_service = knowledge_service
        self._gap_service = gap_service or KnowledgeGapService()
        self._memory = memory or ConversationMemory()
        self._rag_pipeline = rag_pipeline

    def answer(self, question: str, course_id: str, conversation_id: str) -> AgentAnswer:
        query_type = self._classify_query(question)
        self._memory.append(conversation_id=conversation_id, role="student", content=question)
        if self._rag_pipeline is not None:
            return self._answer_with_rag_pipeline(
                question=question,
                course_id=course_id,
                conversation_id=conversation_id,
                query_type=query_type,
            )
        citations = self._knowledge_service.search(course_id=course_id, query=question, limit=3)
        confidence = min(0.95, 0.45 + (0.2 * len(citations)))
        low_confidence = confidence < 0.6
        answer = self._compose_answer(question=question, citations_count=len(citations), low_confidence=low_confidence)
        self._memory.append(conversation_id=conversation_id, role="assistant", content=answer)
        if low_confidence:
            self._gap_service.create_gap(course_id=course_id, question=question, confidence=confidence)
        return AgentAnswer(
            answer=answer,
            confidence=round(confidence, 2),
            citations=citations,
            low_confidence=low_confidence,
            trace={
                "conversation_id": conversation_id,
                "query_type": query_type,
                "retrieval_strategy": "hybrid_vector_keyword_rerank",
                "candidate_count": len(citations),
                "memory_summary": self._memory.summarize(conversation_id),
            },
        )

    def stream_answer(
        self,
        question: str,
        course_id: str,
        conversation_id: str,
    ) -> Iterator[dict[str, Any]]:
        yield {"event": "answer.started", "data": {"conversation_id": conversation_id}}
        result = self.answer(question=question, course_id=course_id, conversation_id=conversation_id)
        for citation in result.citations:
            yield {
                "event": "answer.citation",
                "data": {
                    "document_id": citation.document_id,
                    "chunk_id": citation.chunk_id,
                    "score": citation.score,
                },
            }
        yield {"event": "answer.delta", "data": {"text": result.answer}}
        yield {"event": "answer.completed", "data": {"confidence": result.confidence}}

    def refresh_knowledge_index(self) -> None:
        if self._rag_pipeline is not None:
            self._rag_pipeline.refresh_from_knowledge_service(self._knowledge_service)

    def _classify_query(self, question: str) -> str:
        word_count = len(question.split())
        if word_count <= 4:
            return "direct"
        if word_count <= 12:
            return "ambiguous"
        return "broad"

    def _compose_answer(self, question: str, citations_count: int, low_confidence: bool) -> str:
        prefix = "Reference-backed answer" if not low_confidence else "Low-confidence answer"
        return f"{prefix}: found {citations_count} relevant source segments for: {question}"

    def _answer_with_rag_pipeline(
        self,
        question: str,
        course_id: str,
        conversation_id: str,
        query_type: str,
    ) -> AgentAnswer:
        if self._rag_pipeline is None:
            raise RuntimeError("RAG pipeline is not configured")
        result = self._rag_pipeline.answer(question=question, course_id=course_id, limit=3)
        low_confidence = result.confidence < 0.6
        self._memory.append(conversation_id=conversation_id, role="assistant", content=result.answer)
        if low_confidence:
            self._gap_service.create_gap(course_id=course_id, question=question, confidence=result.confidence)
        return AgentAnswer(
            answer=result.answer,
            confidence=result.confidence,
            citations=result.citations,
            low_confidence=low_confidence,
            trace={
                "conversation_id": conversation_id,
                "query_type": query_type,
                "retrieval_strategy": "hybrid_rag_pipeline",
                "candidate_count": len(result.citations),
                "memory_summary": self._memory.summarize(conversation_id),
            },
        )
