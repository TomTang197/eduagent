from __future__ import annotations

from collections.abc import Iterator
from typing import Any, Protocol, TypedDict

from langgraph.graph import END, START, StateGraph

from app.domain.models import AgentAnswer
from app.services.conversation_memory import ConversationMemory
from app.services.knowledge_gap_service import KnowledgeGapService
from app.services.knowledge_service import KnowledgeService


class RagAnswerPipeline(Protocol):
    def answer(self, question: str, course_id: str, limit: int = 3) -> Any:
        pass


class QAState(TypedDict):
    question: str
    course_id: str
    conversation_id: str
    query_type: str
    answer: str
    confidence: float
    citations: list[Any]
    low_confidence: bool
    step: int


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
        self._graph = self._build_graph()

    def _build_graph(self) -> Any:
        builder = StateGraph(QAState)

        def classify_node(state: QAState) -> dict[str, Any]:
            question = state.get("question", "")
            word_count = len(question.split())
            if word_count <= 4:
                query_type = "direct"
            elif word_count <= 12:
                query_type = "ambiguous"
            else:
                query_type = "broad"
            return {"query_type": query_type, "step": state.get("step", 0) + 1}

        def answer_node(state: QAState) -> dict[str, Any]:
            question = state.get("question", "")
            course_id = state.get("course_id", "")
            
            if self._rag_pipeline is not None:
                result = self._rag_pipeline.answer(question=question, course_id=course_id, limit=3)
                answer = result.answer
                confidence = result.confidence
                citations = result.citations
            else:
                citations = self._knowledge_service.search(course_id=course_id, query=question, limit=3)
                confidence = min(0.95, 0.45 + (0.2 * len(citations)))
                low_conf = confidence < 0.6
                prefix = "Reference-backed answer" if not low_conf else "Low-confidence answer"
                answer = f"{prefix}: found {len(citations)} relevant source segments for: {question}"
                confidence = round(confidence, 2)

            low_confidence = confidence < 0.6
            return {
                "answer": answer,
                "confidence": confidence,
                "citations": citations,
                "low_confidence": low_confidence,
                "step": state.get("step", 0) + 1,
            }

        def gap_node(state: QAState) -> dict[str, Any]:
            if state.get("low_confidence"):
                self._gap_service.create_gap(
                    course_id=state.get("course_id", ""),
                    question=state.get("question", ""),
                    confidence=state.get("confidence", 0.0),
                )
            return {"step": state.get("step", 0) + 1}

        builder.add_node("classify", classify_node)
        builder.add_node("answer", answer_node)
        builder.add_node("gap_check", gap_node)
        
        builder.add_edge(START, "classify")
        builder.add_edge("classify", "answer")
        builder.add_edge("answer", "gap_check")
        builder.add_edge("gap_check", END)
        
        return builder.compile()

    def answer(self, question: str, course_id: str, conversation_id: str) -> AgentAnswer:
        self._memory.append(conversation_id=conversation_id, role="student", content=question)
        
        state = self._graph.invoke({
            "question": question,
            "course_id": course_id,
            "conversation_id": conversation_id,
            "step": 0,
        })
        
        self._memory.append(conversation_id=conversation_id, role="assistant", content=state.get("answer", ""))
        
        return AgentAnswer(
            answer=state.get("answer", ""),
            confidence=state.get("confidence", 0.0),
            citations=state.get("citations", []),
            low_confidence=state.get("low_confidence", False),
            trace={
                "conversation_id": conversation_id,
                "query_type": state.get("query_type", "unknown"),
                "retrieval_strategy": "hybrid_rag_pipeline" if self._rag_pipeline else "hybrid_vector_keyword_rerank",
                "candidate_count": len(state.get("citations", [])),
                "memory_summary": self._memory.summarize(conversation_id),
                "graph_steps": state.get("step", 0),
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
            if hasattr(self._rag_pipeline, "refresh_from_knowledge_service"):
                self._rag_pipeline.refresh_from_knowledge_service(self._knowledge_service)
