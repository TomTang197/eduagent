from __future__ import annotations

from collections.abc import Iterator
from typing import Any

from app.domain.models import AgentAnswer
from app.services.conversation_memory import ConversationMemory
from app.services.knowledge_gap_service import KnowledgeGapService
from app.services.knowledge_service import KnowledgeService


class QAAgent:
    def __init__(
        self,
        knowledge_service: KnowledgeService,
        gap_service: KnowledgeGapService | None = None,
        memory: ConversationMemory | None = None,
    ) -> None:
        self._knowledge_service = knowledge_service
        self._gap_service = gap_service or KnowledgeGapService()
        self._memory = memory or ConversationMemory()

    def answer(self, question: str, course_id: str, conversation_id: str) -> AgentAnswer:
        query_type = self._classify_query(question)
        self._memory.append(conversation_id=conversation_id, role="student", content=question)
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
