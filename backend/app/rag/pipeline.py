from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from app.domain.models import Citation
from app.rag.retrieval import (
    BM25KeywordRetriever,
    DeterministicReranker,
    HybridRetriever,
    InMemoryVectorStore,
    RetrievedChunk,
    StaticEmbeddingProvider,
)
from app.services.knowledge_service import KnowledgeService


class LLMProvider(Protocol):
    def generate(self, question: str, contexts: list[str]) -> str:
        pass


@dataclass(frozen=True)
class RagResponse:
    answer: str
    confidence: float
    citations: list[Citation]
    retrieved_chunks: list[RetrievedChunk]


class RagPipeline:
    def __init__(self, retriever: HybridRetriever, llm_provider: LLMProvider) -> None:
        self._retriever = retriever
        self._llm_provider = llm_provider

    @classmethod
    def from_knowledge_service(
        cls,
        knowledge_service: KnowledgeService,
        llm_provider: LLMProvider,
        reranker: Any | None = None,
    ) -> "RagPipeline":
        from app.rag.retrieval import DeterministicReranker
        # Use knowledge_service._vector_store if it exists, otherwise InMemory
        v_store = getattr(knowledge_service, "_vector_store", None)
        if v_store is None:
            embeddings = StaticEmbeddingProvider()
            v_store = InMemoryVectorStore(embedding_provider=embeddings)
            v_store.index(knowledge_service.export_chunks())
            
        retriever = HybridRetriever(
            vector_store=v_store,
            keyword_retriever=BM25KeywordRetriever(knowledge_service.export_chunks()),
            reranker=reranker or DeterministicReranker(),
        )
        return cls(retriever=retriever, llm_provider=llm_provider)

    def refresh_from_knowledge_service(self, knowledge_service: KnowledgeService, reranker: Any | None = None) -> None:
        from app.rag.retrieval import DeterministicReranker
        v_store = getattr(knowledge_service, "_vector_store", None)
        if v_store is None:
            embeddings = StaticEmbeddingProvider()
            v_store = InMemoryVectorStore(embedding_provider=embeddings)
            v_store.index(knowledge_service.export_chunks())
            
        self._retriever = HybridRetriever(
            vector_store=v_store,
            keyword_retriever=BM25KeywordRetriever(knowledge_service.export_chunks()),
            reranker=reranker or getattr(self._retriever, "_reranker", DeterministicReranker()),
        )

    def answer(self, question: str, course_id: str, limit: int = 3) -> RagResponse:
        chunks = self._retriever.retrieve(course_id=course_id, query=question, limit=limit)
        answer = self._llm_provider.generate(
            question=question,
            contexts=[chunk.text for chunk in chunks],
        )
        citations = [
            Citation(
                document_id=chunk.document_id,
                chunk_id=chunk.chunk_id,
                title=chunk.title,
                score=chunk.score,
            )
            for chunk in chunks
        ]
        confidence = min(0.95, 0.55 + (0.15 * len(citations)))
        if answer and citations:
            confidence = max(confidence, 0.8)
        return RagResponse(
            answer=answer,
            confidence=round(confidence, 2),
            citations=citations,
            retrieved_chunks=chunks,
        )
