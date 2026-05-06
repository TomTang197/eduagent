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
    ) -> "RagPipeline":
        return cls(
            retriever=_build_hybrid_retriever(knowledge_service.export_chunks()),
            llm_provider=llm_provider,
        )

    def refresh_from_knowledge_service(self, knowledge_service: KnowledgeService) -> None:
        self._retriever = _build_hybrid_retriever(knowledge_service.export_chunks())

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


def _build_hybrid_retriever(chunks: list[dict[str, str]]) -> HybridRetriever:
    embeddings = StaticEmbeddingProvider()
    vector_store = InMemoryVectorStore(embedding_provider=embeddings)
    vector_store.index(chunks)
    return HybridRetriever(
        vector_store=vector_store,
        keyword_retriever=BM25KeywordRetriever(chunks),
        reranker=DeterministicReranker(),
    )
